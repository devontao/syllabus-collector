import http.client, os, json, fnmatch, uuid
import pandas as pd
from tqdm import tqdm
from dotenv import load_dotenv

load_dotenv()

def get_links(school, course, year):
    """
    Takes in relevant search parameters and returns links for top results on Google Search,
    filtered to only contain links from .edu domains, Google Sites, or GitHub Pages.

    Inputs:
        school (str): name of school
        course (str): name of course
        year (int): year

    Outputs:
        filtered_links (str[]): filtered URLs of search results
    """
    conn = http.client.HTTPSConnection("google.serper.dev")
    payload = ''
    headers = {}
    school_q_format = "+".join(school.split())
    course_q_format = "+".join(course.split())
    # Combine information into search string
    # try removing the dates?
    query = f"/search?q={school_q_format}+{course_q_format}+syllabus+{year}&apiKey={os.getenv('API_KEY')}"
    conn.request("GET", query, payload, headers)
    res = conn.getresponse()
    data = json.loads(res.read())
    # Get top 3 results for each query
    links = [result['link'] for result in data['organic'][:3]]
    # Filter links to only allow specific URL patterns
    return filter_links(links)

def filter_links(links, allowed=["*.edu*", "*sites.google.com*", "*.github.io*"], banned=["*catalog.*", "*catalogue.*"]):
    """
    Filters a list of links to those only with the allowed patterns. Search results are restricted
    to public sites only (i.e. university websites, Google Sites, and GitHub Pages), and university
    catalog pages are filtered out.

    Inputs:
        links (str[]): list of links
        allowed (str[], default ["*.edu*", "*sites.google.com*", "*.github.io*"]): list of allowed URL patterns
        banned (str[], default ["*catalog.*", "*catalogue.*"]) list of banned URL patterns
    
    Outputs:
        filtered_links (str[]): filtered list of links
    """
    return [link for link in links 
            if any(fnmatch.fnmatch(link, pattern) for pattern in allowed)
            and not any(fnmatch.fnmatch(link, pattern) for pattern in banned)
    ]

def links_to_df(inst_type, inst, courses, years, verbose=False):
    """
    Given syllabus information, searches for relevant URLs and returns a pandas data frame.

    Inputs:
        inst_type (str): type of institution, i.e. R1, LAC, CC
        inst (str): name of institution
        courses (str[]): list of course names
        years (int[]): list of years

    Outputs:
        link_df (pd.DataFrame): pandas data frame of links and other relevant information
    """
    links = []
    link_df = pd.DataFrame({
        'id': pd.Series(dtype='string'),
        'school': pd.Series(dtype='string'),
        'instType': pd.Series(dtype='string'),
        'course': pd.Series(dtype='string'),
        'year': pd.Series(dtype='string'),
        'url': pd.Series(dtype='string'),
    })
    if verbose:
        print(f"Getting links for {inst}")
    for course in tqdm(courses):
        for year in years:
            links = get_links(inst, course, year)
            link_df = pd.concat([link_df, pd.DataFrame({
                'id': [str(uuid.uuid4()) for _ in range(len(links))], # generate unique ids for each link
                'school': [inst] * len(links),
                'instType': [inst_type] * len(links),
                'course': [course] * len(links),
                'year': [year] * len(links),
                'url': links,
            })])
    return link_df

def download_pdfs(page, link_df, file_path, verbose=False):
    syllabus_ids = []
    if verbose:
        print("Downloading PDFs")
    seen_urls = set()
    for link in tqdm(link_df.itertuples(index=False)):
        # Avoid duplicates
        if not link.url in seen_urls:
            seen_urls.add(link.url)
            # Try/except because the page may not load
            try:
                page.goto(link.url)
                html = page.content()
                # Only save syllabi
                if "syllabus" in html.lower():
                    # Save PDF if it is a unique syllabus
                    if verbose:
                        print("Syllabus found")
                    pdf_path = f"{file_path}/{link.id}.pdf"
                    page.pdf(path=pdf_path)
                    syllabus_ids.append(link.id)
                else:
                    if verbose:
                        print("Not a syllabus")
            except:
                if verbose:
                    print("Error, going next")
        else:
            if verbose:
                print("Duplicate")
    return syllabus_ids