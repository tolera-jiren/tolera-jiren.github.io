import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote

ORCID = "0000-0001-5905-1142"

def fetch(url, accept="application/json"):
    request = Request(url, headers={
        "Accept": accept,
        "User-Agent": "ToleraJirenAcademicWebsite/1.0"
    })
    with urlopen(request, timeout=20) as response:
        return json.load(response)

def value(data, *keys):
    for key in keys:
        if not isinstance(data, dict):
            return ""
        data = data.get(key)
    return data or ""

data = fetch(
    f"https://pub.orcid.org/v3.0/{ORCID}/works",
    "application/vnd.orcid+json"
)

publications = []

for group in data["group"]:
    summaries = group.get("work-summary", [])
    if not summaries:
        continue

    work = summaries[0]
    title = value(work, "title", "title", "value")
    year = value(work, "publication-date", "year", "value")
    journal = value(work, "journal-title", "value")
    work_type = work.get("type", "other")

    doi = ""
    for summary in summaries:
        ids = value(summary, "external-ids", "external-id") or []
        for item in ids:
            if (item.get("external-id-type") == "doi"
                and item.get("external-id-relationship") == "self"):
                doi = item.get("external-id-value", "")
                break
        if doi:
            break

    authors = ""

    if doi:
        try:
            crossref = fetch(
                "https://api.crossref.org/works/"
                + quote(doi, safe="/")
            )["message"]

            authors = ", ".join(
                author.get("name") or
                " ".join(filter(None, [
                    author.get("given"),
                    author.get("family")
                ]))
                for author in crossref.get("author", [])
            )

            journals = crossref.get("container-title", [])
            if journals:
                journal = journals[0]

        except Exception as error:
            print(f"Crossref unavailable for {doi}: {error}")

    path = (
        f"https://doi.org/{doi}" if doi
        else f"https://orcid.org/{ORCID}"
    )

    publications.append({
        "title": title,
        "authors": authors,
        "journal": journal,
        "year": str(year),
        "path": path,
        "categories": [
            work_type.replace("-", " ").title()
        ]
    })

publications.sort(
    key=lambda item: item["year"],
    reverse=True
)

Path("publications-data.yml").write_text(
    json.dumps(publications, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print(f"Successfully retrieved {len(publications)} records.")
