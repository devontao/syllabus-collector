import os, yaml
import pandas as pd
from playwright.sync_api import sync_playwright
from modules.syllabus_search import links_to_df, download_pdfs
from tqdm import tqdm

def main():
    config = yaml.safe_load(open("config.yaml"))
    inst_type = 'CC'
    unsampled_path = f"{config['paths']['unsampled']}/{inst_type}_unsampled.txt"
    sampled_path = f"{config['paths']['sampled']}/{inst_type}_sampled.txt"

    with open(unsampled_path) as f:
        unsampled_insts = f.read().splitlines()

    for inst_name in tqdm(unsampled_insts):
        # Get all relevant links
        link_df = links_to_df(inst_type, inst_name, config['courses'], config['years'], verbose=True)

        # Download PDFs of all relevant syllabi
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_context().new_page()
            syllabus_ids = download_pdfs(page, link_df, file_path=f"{config['paths']['PDF']}/{inst_type}")
        
        # Remove irrelevant links from data frame and save
        syllabus_df = link_df[link_df['id'].isin(syllabus_ids)]
        syllabus_df.to_csv(f"{config['paths']['csv']}/{inst_type}_syllabi.csv", mode='a', index=False, header=False)

        # Keep track of which institutions have already been seen
        with open(sampled_path, "a") as f:
            f.write(inst_name + "\n")
        with open(unsampled_path, "r") as f:
            lines = f.readlines()
        with open(unsampled_path, "w") as f:
            f.writelines(lines[1:])

if __name__ == "__main__":
    main()
