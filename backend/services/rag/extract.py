import io
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from pypdf import PdfReader


def extract_content(content_type, file_path: Path):
    if content_type == "text/plain":
        # Open the text file and return the contents
        return file_path.read_text(encoding="utf-8", errors="replace")

    if content_type == "text/html":
        # Open the html file using BeautifulSoup
        soup_object = BeautifulSoup(
            file_path.read_text(encoding="utf-8", errors="replace"), "html.parser"
        )

        # Get the title of the page
        title = soup_object.title.get_text(strip=True) if soup.title else ""

        # Remove the rest of the head and some other tags that will
        # not be usefull in context extraction
        for tag in soup_object(
            [
                "script",
                "style",
                "noscript",
                "template",
                "head",
                "svg",
                "form",
                "input",
                "button",
                "select",
                "textarea",
                "option",
                "label",
            ]
        ):
            tag.decompose()
        # Get the rest of the remaing body
        body = soup_object.get_text(separator="\n", strip=True)

        # Concatinate them and return it
        return f"{title}\n\n{body}" if title else body

    if content_type == "text/markdown":
        # Open the markdown file
        text = file_path.read_text(encoding="utf-8", errors="replace")

        # Remove any comments from the file
        text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)

        # Since we wont be able to add the images,
        # we keep their alt text as a replacement
        text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)

        # Remove any unwanted tags like how we did
        # with the soup_object
        text = re.sub(
            r"<(script|style|iframe)\b.*?</\1>",
            "",
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )
        return text

    if content_type == "application/pdf":
        # Open the pdf and extract the contents of every page iteratively
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
