import http.client
from dotenv import load_dotenv
import os
import json
import fnmatch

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