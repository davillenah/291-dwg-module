---
name: study-library
description: Study the standards and documents of the private library, once each, with two Haiku readers and then two Sonnet verifiers that check and correct. Use also whenever a document is to be researched or its data extracted.
---

# Study the private library

Invoking this skill authorises two `document-reader` and two `document-verifier` agents, only for pending documents.
No more than that, and never the verifiers before the readers' results are stored.

1. `python harness.py library` lists every document as new, changed or studied. Study only new and changed ones,
   unless the user names a studied one.
2. Prepare: `python harness.py library split <document>` writes blocks of 10 pages in the hidden folder. Render the
   pages with `tools/render_pdf_pages.ps1` (Windows) or `tools/render_pdf_pages.py` (Poppler) into a temporary folder.
3. **Read.** Start the two `document-reader` agents (Haiku, low effort) together, each with half of the page range,
   the paths of its blocks and page images, and where the stored data is.
4. **Store.** Record their results in English. From a published standard: `knowledge/experts/<standard>.json`, and
   tables and figures as JSON in `knowledge/standards/<standard>/tables/`, with file and page. From any other
   document, privately: `library/memory/<expert>.json`. Use
   `python harness.py knowledge --file <that file> import <results.json>`
5. **Verify and correct.** Start the two `document-verifier` agents (Sonnet, medium effort) together. Give each the
   page images and an explicit list of files. The two lists never share a file; a file that spans both ranges goes
   to one of them.
6. **Close.** Check every changed number, sign or limit against the page yourself. Run the tests and
   `python tools/check_privacy.py`. Delete the temporary page images.
7. `python harness.py library done <document> --by document-verifier`, only for documents actually read and
   verified.
8. Tell the user what was corrected, what stays doubtful, which pages were skipped, and that this is not a review by
   a professional.

If an agent fails or hits a usage limit, resume it; do not mark the document studied without both verifications.
