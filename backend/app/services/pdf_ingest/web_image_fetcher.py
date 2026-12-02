"""Web Image Search Fallback Service (`web_image_fetcher.py`).

Pipeline:
1. PyMuPDF (`diagram_cropper.py`) crops diagrams directly from uploaded PDFs first.
2. When a topic/sub-topic requires a diagram absent from the PDFs, the LLM emits
   `DiagramReference(source_type='web_search', diagram_search_query=...)`.
3. This service searches DuckDuckGo / Wikimedia / Serper for a clean educational
   diagram, downloads and validates the image, uploads it to Supabase Storage, and
   resolves it into a `DiagramAsset` so raw diagram IDs never appear in PDF/PPTX.
"""
