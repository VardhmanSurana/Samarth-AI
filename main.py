from datagovindia import DataGovIndia
import os
import numpy as np
import pandas as pd

if __name__ == '__main__':
    datagovindia_api_key = os.getenv("DATAGOVINDIA_API_KEY")

    data_gov_india = DataGovIndia(api_key=datagovindia_api_key)
    argi_org = data_gov_india.search('Ministry of Agriculture and Farmers Welfare',search_fields=['orgs'])
    imd_org = data_gov_india.search('India Meteorological Department (IMD)',search_fields=['orgs'])
    argi_org_df = pd.DataFrame(argi_org)
    imd_org_df = pd.DataFrame(imd_org)
    #merge the two dataframes
    org_df = pd.concat([argi_org_df,imd_org_df],axis=0)
    print(org_df.head(5))
