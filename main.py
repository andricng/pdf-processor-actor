"""
Apify Actor wrapper for PDF Processor
Integrates PyMuPDF and Playwright (Chrome) with Apify.
"""

from apify import Actor
import aiohttp
import base64
import io
import fitz  # PyMuPDF
import json
import os
import nest_asyncio

# Allow nested event loops for Playwright
nest_asyncio.apply()

async def main():
    async with Actor:
        actor_input = await Actor.get_input() or {}
        
        # Determine Action
        action = actor_input.get('action') or actor_input.get('operation', 'extract-text')
        
        # Inputs
        target_url = actor_input.get('pdfUrl') or actor_input.get('url')
        html_content = actor_input.get('html')  # <--- NEW INPUT
        pdf_base64 = actor_input.get('pdfBase64')
        page_numbers_input = actor_input.get('pageNumbers', [])
        save_to_kvs = actor_input.get('saveToKeyValueStore', True)
        
        Actor.log.info(f'Starting action: {action}')
        
        try:
            # --- ACTION 1: HTML TO PDF (New) ---
            if action == 'html-to-pdf':
                if not html_content:
                    raise ValueError("Missing 'html' input for html-to-pdf action.")
                result = await convert_html_to_pdf(html_content, save_to_kvs)

            # --- ACTION 2: URL TO PDF ---
            elif action == 'url-to-pdf':
                if not target_url:
                    raise ValueError("Missing 'pdfUrl' (target website) for url-to-pdf action.")
                result = await convert_url_to_pdf(target_url, save_to_kvs)
            
            # --- ACTION 3 & 4: PDF MANIPULATION (PyMuPDF) ---
            else:
                # Download/Decode logic
                pdf_content = None
                if pdf_base64:
                    Actor.log.info('Using base64 PDF input')
                    pdf_content = base64.b64decode(pdf_base64)
                elif target_url:
                    Actor.log.info(f'Downloading PDF from {target_url}')
                    async with aiohttp.ClientSession() as session:
                        async with session.get(target_url) as response:
                            if response.status == 200:
                                pdf_content = await response.read()
                            else:
                                raise Exception(f'Failed to download PDF: HTTP {response.status}')
                else:
                    raise ValueError('Either pdfUrl, url, html, or pdfBase64 must be provided')

                if action == 'extract-text':
                    result = await extract_text(pdf_content)
                elif action == 'merge-pages':
                    result = await merge_pages(pdf_content, page_numbers_input, save_to_kvs)
                else:
                    raise ValueError(f'Unknown action: {action}')
            
            # Save Output
            await Actor.push_data({
                'action': action,
                'status': 'success',
                **result
            })
            
            Actor.log.info(f'Action {action} completed successfully')
            
        except Exception as e:
            Actor.log.error(f'Error: {str(e)}')
            await Actor.fail(status_message=f"Run failed: {str(e)}")

# --- NEW FUNCTION: HTML STRING TO PDF ---
async def convert_html_to_pdf(html_string, save_to_kvs):
    """Renders HTML string to PDF using Playwright with specific options"""
    from playwright.async_api import async_playwright
    
    Actor.log.info("Launching Chrome to convert HTML to PDF...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        # Load the HTML content directly
        await page.set_content(html_string, wait_until="networkidle")
        
        # Generate PDF with your specific options
        pdf_bytes = await page.pdf(
            format="A4",
            print_background=True,
            margin={
                "top": "1cm",
                "bottom": "1cm",
                "left": "1cm",
                "right": "1cm"
            }
        )
        await browser.close()
        
        Actor.log.info("PDF generated successfully via Chrome")

        # Save result
        result = {'status': 'generated'}
        
        if save_to_kvs:
            key = 'OUTPUT_PDF'
            await Actor.set_value(key, pdf_bytes, content_type='application/pdf')
            
            store_id = os.environ.get('APIFY_DEFAULT_KEY_VALUE_STORE_ID')
            result['mergedPdfKey'] = key
            result['mergedPdfUrl'] = f'https://api.apify.com/v2/key-value-stores/{store_id}/records/{key}'
            Actor.log.info(f"Saved to {result['mergedPdfUrl']}")
            
        return result

# --- EXISTING FUNCTION: URL TO PDF ---
async def convert_url_to_pdf(url, save_to_kvs):
    from playwright.async_api import async_playwright
    Actor.log.info(f"Launching Chrome to capture: {url}")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")
        pdf_bytes = await page.pdf(format="A4", print_background=True)
        await browser.close()
        
        if save_to_kvs:
            key = 'OUTPUT_PDF'
            await Actor.set_value(key, pdf_bytes, content_type='application/pdf')
            store_id = os.environ.get('APIFY_DEFAULT_KEY_VALUE_STORE_ID')
            return {'mergedPdfKey': key, 'mergedPdfUrl': f'https://api.apify.com/v2/key-value-stores/{store_id}/records/{key}'}
        return {}

# --- EXISTING FUNCTIONS (PyMuPDF) ---
async def extract_text(pdf_content):
    with fitz.open(stream=pdf_content, filetype="pdf") as doc:
        pages_data = []
        for i, page in enumerate(doc):
            text = page.get_text() or ""
            clean_text = text.replace('\n', ' ').strip()
            pages_data.append({ "page_number": i + 1, "text_snippet": clean_text[:2000] })
        return {'extractedText': pages_data, 'totalPages': len(doc)}

async def merge_pages(pdf_content, page_numbers_input, save_to_kvs):
    selected_indices = []
    try:
        if isinstance(page_numbers_input, list): selected_indices = [int(x) for x in page_numbers_input]
        elif isinstance(page_numbers_input, str):
            s = page_numbers_input.strip()
            selected_indices = json.loads(s) if s.startswith("[") else [int(x) for x in s.split(",")]
        elif isinstance(page_numbers_input, int): selected_indices = [page_numbers_input]
    except: selected_indices = []

    with fitz.open(stream=pdf_content, filetype="pdf") as src_doc:
        out_doc = fitz.open()
        for i in selected_indices:
            if 0 <= i < len(src_doc): out_doc.insert_pdf(src_doc, from_page=i, to_page=i)
        
        output_stream = io.BytesIO()
        out_doc.save(output_stream)
        pdf_bytes = output_stream.getvalue()
        
        if save_to_kvs:
            key = 'OUTPUT_PDF'
            await Actor.set_value(key, pdf_bytes, content_type='application/pdf')
            store_id = os.environ.get('APIFY_DEFAULT_KEY_VALUE_STORE_ID')
            return {'mergedPdfKey': key, 'mergedPdfUrl': f'https://api.apify.com/v2/key-value-stores/{store_id}/records/{key}'}
        return {}

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())