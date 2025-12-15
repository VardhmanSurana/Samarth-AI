# build_vector_index.py
import json
import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path
from tqdm import tqdm
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_PATH = Path("chroma_db")
METADATA_DIR = Path("data/metadata")

# ------------------------------------------------------------------
# Load models
# ------------------------------------------------------------------
print("Loading embedding model...")
MODEL = SentenceTransformer(MODEL_NAME)

print("Initializing LLM for description generation...")
LLM = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=os.getenv("NVIDIA_API_KEY"))
MODEL_NAME_LLM = "meta/llama-3.3-70b-instruct"

def generate_description(title: str, api_filters: list, keywords: list, sample_records: list) -> str:
    """Generate a description for an API using LLM with rate limit handling."""
    
    try:
        # Build context from available information
        context_parts = [f"API Title: {title}"]
        
        if keywords:
            context_parts.append(f"Domain/Keywords: {', '.join(keywords)}")
        
        if api_filters:
            # Group filters by type
            temporal_filters = [f for f in api_filters if any(x in f.lower() for x in ['year', 'month', 'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec', 'season', 'annual'])]
            location_filters = [f for f in api_filters if any(x in f.lower() for x in ['state', 'district', 'region'])]
            other_filters = [f for f in api_filters if f not in temporal_filters and f not in location_filters]
            
            filter_desc = []
            if location_filters:
                filter_desc.append(f"Location filters: {', '.join(location_filters[:5])}")
            if temporal_filters:
                filter_desc.append(f"Time filters: {', '.join(temporal_filters[:5])}")
            if other_filters:
                filter_desc.append(f"Other filters: {', '.join(other_filters[:5])}")
            
            if filter_desc:
                context_parts.append("\n".join(filter_desc))
        
        if sample_records and len(sample_records) > 0:
            sample = sample_records[0]
            fields = list(sample.keys())[:10]
            context_parts.append(f"Data fields: {', '.join(fields)}")
            
            # Show sample values for context
            sample_values = []
            for key, value in list(sample.items())[:3]:
                sample_values.append(f"{key}={value}")
            if sample_values:
                context_parts.append(f"Sample data: {', '.join(sample_values)}")
        
        context = "\n".join(context_parts)
        
        prompt = f"""Generate a clear, informative description (2-3 sentences) for this Indian agricultural/climate data API.

{context}

Requirements:
- Explain what data this API provides
- Mention the geographic scope (India, states, districts, etc.)
- Mention the time period if evident
- Mention key filters available to users
- Be specific and factual

Description:"""
        
        response = LLM.chat.completions.create(
            model=MODEL_NAME_LLM,
            messages=[
                {"role": "system", "content": "You are a data catalog expert specializing in agricultural and climate data APIs. Generate clear, informative descriptions that help users understand what data is available and how to query it."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )
        description = response.choices[0].message.content.strip()
        
        # Remove quotes if present
        if description.startswith('"') and description.endswith('"'):
            description = description[1:-1]
        
        return description
        
    except Exception as e:
        error_msg = str(e)
        
        print(f"  Warning: Failed to generate description: {e}")
        return title  # Fallback to title

# ------------------------------------------------------------------
# Initialize ChromaDB (delete old collection if exists)
# ------------------------------------------------------------------
print("Initializing ChromaDB...")
client = chromadb.PersistentClient(path=str(CHROMA_PATH))

# Delete old collection
try:
    client.delete_collection("datasets")
    print("Deleted old collection")
except:
    pass

# Create new collection
collection = client.create_collection(
    name="datasets",
    metadata={"hnsw:space": "cosine"}
)

# ------------------------------------------------------------------
# Load enhanced metadata and build index
# ------------------------------------------------------------------
metadata_files = list(METADATA_DIR.glob("*.json"))
print(f"Found {len(metadata_files)} metadata files")

texts = []
metadatas = []
ids = []

print("Building embedding text from enhanced metadata...")
print("Regenerating ALL descriptions using LLM for consistency...")

generated_desc_count = 0
start_time = time.time()

for json_path in tqdm(metadata_files, desc="Processing"):
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        resource_id = data["resource_id"]
        title = (data.get("title") or "").strip()
        api_filters = data.get("api_filters", [])
        rag_meta = data.get("rag_metadata", {})
        keywords = rag_meta.get("keywords", [])
        sample_records = data.get("sample_records", [])
        
        # Generate description using LLM for ALL APIs
        desc = generate_description(title, api_filters, keywords, sample_records)
        
        # Save generated description back to metadata file
        data["description"] = desc
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        generated_desc_count += 1
        tqdm.write(f"Generated: {title[:60]}...")
        
        # Build rich text: title + description + keywords + filters
        parts = [title, desc]
        if keywords:
            parts.append(f"Keywords: {' '.join(keywords)}")
        if api_filters:
            parts.append(f"Filters: {' '.join(api_filters)}")
        
        rich_text = "  ||  ".join(p for p in parts if p)
        if not rich_text:
            rich_text = "untitled dataset"
        
        # Metadata for ChromaDB
        metadata = {
            "resource_id": resource_id,
            "title": title,
            "api_filters": json.dumps(api_filters),
            "keywords": json.dumps(keywords),
        }
        
        texts.append(rich_text)
        metadatas.append(metadata)
        ids.append(resource_id)
        
    except Exception as e:
        print(f"Error loading {json_path}: {e}")

# ------------------------------------------------------------------
# Encode + Add to Chroma
# ------------------------------------------------------------------
print(f"Encoding {len(texts)} documents...")
embeddings = MODEL.encode(texts, batch_size=32, show_progress_bar=True).tolist()

print("Adding to ChromaDB...")
collection.add(
    embeddings=embeddings,
    documents=texts,
    metadatas=metadatas,
    ids=ids
)

# ------------------------------------------------------------------
# Final Report
# ------------------------------------------------------------------
print("\n" + "="*60)
print("Vector Index Rebuilt!")
print("="*60)
print(f"Path:       {CHROMA_PATH}")
print(f"Collection: {collection.name}")
print(f"Total:      {collection.count()}")
elapsed_time = time.time() - start_time
print(f"\nMetadata files processed: {len(metadata_files)}")
print(f"Descriptions generated by LLM: {generated_desc_count}")
print(f"Time elapsed: {elapsed_time / 60:.1f} minutes")
print(f"\nExample text:\n{texts[0][:200]}{'...' if len(texts[0]) > 200 else ''}")