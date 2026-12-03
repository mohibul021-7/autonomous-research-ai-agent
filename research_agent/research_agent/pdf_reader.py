
import pymupdf


def extract_text_from_pdf(pdf_file):
    """
    Extract text from an uploaded PDF file.
    Accepts a Streamlit UploadedFile object.
    """

    try:
        pdf_bytes = pdf_file.getvalue()

        document = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        extracted_pages = []

        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text("text")

            if page_text.strip():
                extracted_pages.append(
                    f"\n--- Page {page_number} ---\n"
                    f"{page_text}"
                )

        document.close()

        extracted_text = "\n".join(extracted_pages)

        if not extracted_text.strip():
            raise ValueError(
                "No readable text found. "
                "This PDF may contain scanned images."
            )

        return extracted_text

    except Exception as error:
        raise ValueError(
            f"PDF extraction failed: {error}"
        ) from error
