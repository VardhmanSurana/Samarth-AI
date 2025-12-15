# Agent Workflow Chat UI

A modern, responsive chat interface for querying agricultural and climate datasets through natural language conversations.

## Features

- 💬 Real-time chat with AI assistant
- 🔄 Session management (create, continue, delete)
- 📊 Display API sources and citations
- 🌓 Dark mode support
- 📱 Responsive design (mobile, tablet, desktop)
- ⚡ Fast and smooth user experience
- 🎨 Clean, modern UI with Tailwind CSS

## Tech Stack

- React 18 with TypeScript
- Tailwind CSS for styling
- Axios for API calls
- Zustand for state management
- React Markdown for rendering responses
- Lucide React for icons

## Prerequisites

- Node.js 16+ and npm
- Backend API running at `http://localhost:8000`

## Installation

1. Install dependencies:
```bash
npm install
```

2. Configure environment variables:
Create a `.env` file in the root directory:
```
REACT_APP_API_URL=http://localhost:8000
REACT_APP_API_KEY=your-secret-api-key-change-this
```

3. Start the development server:
```bash
npm start
```

The app will open at `http://localhost:3000`

## Usage

1. **Start a conversation**: Type your question in the input field and press Enter or click Send
2. **View sources**: AI responses include sources used from the API
3. **Manage sessions**: Click the menu icon to view and manage chat sessions
4. **New chat**: Click "New Chat" to start a fresh conversation
5. **Dark mode**: Toggle dark mode using the moon/sun icon

## Example Queries

- "What is the wheat production in Maharashtra?"
- "Show me rice production trends"
- "What are the major crops in Punjab?"

## Project Structure

```
src/
├── components/          # React components
│   ├── ChatHeader.tsx
│   ├── ChatMessages.tsx
│   ├── ChatMessage.tsx
│   ├── ChatInput.tsx
│   ├── TypingIndicator.tsx
│   ├── SourceCard.tsx
│   └── SessionSidebar.tsx
├── hooks/              # Custom React hooks
│   ├── useChat.ts
│   └── useLocalStorage.ts
├── services/           # API services
│   ├── api.ts
│   └── types.ts
└── App.tsx            # Main app component
```

## Available Scripts

- `npm start` - Run development server
- `npm run build` - Build for production
- `npm test` - Run tests
- `npm run eject` - Eject from Create React App

## API Integration

The app connects to the Agent Workflow API with the following endpoints:

- `POST /query` - Send a query and get response
- `GET /sessions` - List all sessions
- `GET /session/{id}` - Get session details
- `DELETE /session/{id}` - Delete a session
- `GET /health` - Health check

All requests require the `X-API-Key` header.

## Building for Production

```bash
npm run build
```

This creates an optimized production build in the `build/` directory.

## Troubleshooting

**API Connection Issues:**
- Ensure the backend is running at `http://localhost:8000`
- Check that the API key in `.env` matches the backend configuration
- Verify CORS is enabled on the backend

**Dark Mode Not Working:**
- Clear browser localStorage
- Check that Tailwind's dark mode is configured correctly

## License

MIT
