"""
Apify Actor wrapper for PDF Processor
Integrates PyMuPDF with Apify's Actor infrastructure.
"""

from apify import Actor
import aiohttp
import base64
import io
import fitz  # PyMuPDF
import json
import os

async def main():
    async with Actor:
        # Get input
        actor_input = await Actor.get_input() or {}
        
        # 1. Use 'action' as the primary key (fallback to 'operation' for backward compatibility)
        action = actor_input.get('action') or actor_input.get('operation', 'extract-text')
        
        pdf_url = actor_input.get('pdfUrl')
        pdf_base64 = actor_input.get('pdfBase64')
        
        # Handle pageNumbers input (supports both string "0,1" and list [0,1])
        page_numbers_input = actor_input.get('pageNumbers', [])
        
        save_to_kvs = actor_input.get('saveToKeyValueStore', True)
        
        Actor.log.info(f'Starting action: {action}')
        
        try:
            # Get PDF content
            pdf_content = None
            
            if pdf_base64:
                Actor.log.info('Using base64 PDF input')
                pdf_content = base64.b64decode(pdf_base64)
            elif pdf_url:
                Actor.log.info(f'Downloading PDF from {pdf_url}')
                async with aiohttp.ClientSession() as session:
                    async with session.get(pdf_url) as response:
                        if response.status == 200:
                            pdf_content = await response.read()
                        else:
                            raise Exception(f'Failed to download PDF: HTTP {response.status}')
            else:
                raise ValueError('Either pdfUrl or pdfBase64 must be provided')
            
            # Process based on action
            if action == 'extract-text':
                # This function is now EXACTLY as it was in your original code
                result = await extract_text(pdf_content)
            
            elif action == 'merge-pages':
                result = await merge_pages(pdf_content, page_numbers_input, save_to_kvs)
            
            else:
                raise ValueError(f'Unknown action: {action}')
            
            # Save to dataset (Restored original output structure)
            await Actor.push_data({
                'action': action,       # Returns "action" in output now
                'status': 'success',
                **result                # Unpacks extractedText, totalPages, processedPages
            })
            
            Actor.log.info(f'Action {action} completed successfully')
            
        except Exception as e:
            Actor.log.error(f'Error: {str(e)}')
            await Actor.push_data({
                'action': action,
                'status': 'error',
                'error': str(e)
            })
            # Fail the run so n8n knows something went wrong
            await Actor.fail(status_message=f"Run failed: {str(e)}")


async def extract_text(pdf_content):
    """Extract text from PDF pages - RESTORED ORIGINAL LOGIC"""
    
    with fitz.open(stream=pdf_content, filetype="pdf") as doc:
        pages_data = []
        
        for i, page in enumerate(doc):
            text = page.get_text() or ""
            clean_text = text.replace('\n', ' ').strip()
            
            pages_data.append({
                "page_number": i,  # 0-based index as per your original code
                "text_snippet": clean_text[:2000]
            })
        
        Actor.log.info(f'Extracted text from {len(pages_data)} pages')
        
        # Returns the exact keys you had originally
        return {
            'extractedText': pages_data,
            'totalPages': len(doc),
            'processedPages': len(pages_data)
        }


async def merge_pages(pdf_content, page_numbers_input, save_to_kvs):
    """Merge selected pages into a new PDF"""
    
    # Parse page numbers (Handle both list and string inputs safely)
    selected_indices = []
    try:
        if isinstance(page_numbers_input, list):
            selected_indices = [int(x) for x in page_numbers_input]
        elif isinstance(page_numbers_input, str):
            clean_input = page_numbers_input.strip()
            if clean_input.startswith("["):
                selected_indices = json.loads(clean_input)
            else:
                selected_indices = [int(x.strip()) for x in clean_input.split(",")]
        elif isinstance(page_numbers_input, int):
            selected_indices = [page_numbers_input]
    except Exception:
        # Fallback/Empty if invalid
        selected_indices = []

    Actor.log.info(f'Merging pages: {selected_indices}')
    
    # Process with PyMuPDF
    with fitz.open(stream=pdf_content, filetype="pdf") as src_doc:
        out_doc = fitz.open()
        
        pages_merged = 0
        for i in selected_indices:
            if 0 <= i < len(src_doc):
                out_doc.insert_pdf(src_doc, from_page=i, to_page=i)
                pages_merged += 1
            else:
                Actor.log.warning(f'Page {i} not found in document')
        
        # Save to memory buffer
        output_stream = io.BytesIO()
        out_doc.save(output_stream)
        output_stream.seek(0)
        
        result = {
            'totalPages': len(src_doc),
            'processedPages': pages_merged
        }
        
        # Save to Key-Value Store
        if save_to_kvs:
            key = 'OUTPUT_PDF' # Fixed key so n8n can always find it
            
            # Save the file
            await Actor.set_value(key, output_stream.getvalue(), content_type='application/pdf')
            
            # FIX: Use os.environ to avoid the "dict object has no attribute" crash
            store_id = os.environ.get('APIFY_DEFAULT_KEY_VALUE_STORE_ID')
            
            result['mergedPdfKey'] = key
            result['mergedPdfUrl'] = f'https://api.apify.com/v2/key-value-stores/{store_id}/records/{key}'
            
            Actor.log.info(f'Saved merged PDF to Key-Value Store: {key}')
        
        return result

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())