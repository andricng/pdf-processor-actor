"""
Apify Actor wrapper for PDF Processor FastAPI application
This integrates your FastAPI app with Apify's Actor infrastructure
"""

from apify import Actor
import aiohttp
import base64
import io
import fitz  # PyMuPDF
import json
import os  # <--- ADDED THIS

async def main():
    async with Actor:
        # Get input
        actor_input = await Actor.get_input() or {}
        
        # Check for 'operation' OR 'action'
        operation = actor_input.get('operation') or actor_input.get('action') or 'extract-text'
        
        pdf_url = actor_input.get('pdfUrl')
        pdf_base64 = actor_input.get('pdfBase64')
        
        # Handle pageNumbers that might come in as string or list/array
        raw_page_numbers = actor_input.get('pageNumbers', [])
        
        save_to_kvs = actor_input.get('saveToKeyValueStore', True)
        
        Actor.log.info(f'Starting {operation} operation...')
        Actor.log.info(f'Full Input: {actor_input}')
        
        try:
            # Get PDF content
            pdf_content = None
            
            if pdf_base64:
                # Decode base64
                Actor.log.info('Using base64 PDF input')
                pdf_content = base64.b64decode(pdf_base64)
            elif pdf_url:
                # Download PDF
                Actor.log.info(f'Downloading PDF from {pdf_url}')
                async with aiohttp.ClientSession() as session:
                    async with session.get(pdf_url) as response:
                        if response.status == 200:
                            pdf_content = await response.read()
                        else:
                            raise Exception(f'Failed to download PDF: HTTP {response.status}')
            else:
                raise ValueError('Either pdfUrl or pdfBase64 must be provided')
            
            # Process based on operation
            if operation == 'extract-text':
                result = await extract_text(pdf_content)
                # Save to dataset for extraction
                await Actor.push_data({
                    'operation': operation,
                    'status': 'success',
                    **result
                })
                
            elif operation == 'merge-pages':
                # Pass the raw_page_numbers (list or string)
                result = await merge_pages(pdf_content, raw_page_numbers, save_to_kvs)
                Actor.log.info(f"Merge Result Metadata: {result}")

            else:
                raise ValueError(f'Unknown operation: {operation}')
            
            Actor.log.info(f'Operation {operation} completed successfully')
            
        except Exception as e:
            Actor.log.error(f'Error: {str(e)}')
            # --- FIX: Use named argument for status_message ---
            await Actor.fail(status_message=f'Run failed: {str(e)}')


async def extract_text(pdf_content):
    """Extract text from PDF pages"""
    
    with fitz.open(stream=pdf_content, filetype="pdf") as doc:
        pages_data = []
        
        for i, page in enumerate(doc):
            text = page.get_text() or ""
            clean_text = text.replace('\n', ' ').strip()
            
            pages_data.append({
                "page_number": i,
                "text_snippet": clean_text[:2000]
            })
        
        Actor.log.info(f'Extracted text from {len(pages_data)} pages')
        
        return {
            'extractedText': pages_data,
            'totalPages': len(doc),
            'processedPages': len(pages_data)
        }


async def merge_pages(pdf_content, page_numbers_input, save_to_kvs):
    """Merge selected pages into a new PDF"""
    
    # 1. Handle Page Numbers Input (List or String)
    selected_indices = []
    try:
        if isinstance(page_numbers_input, list):
            selected_indices = [int(x) for x in page_numbers_input]
        elif isinstance(page_numbers_input, str):
            clean_str = page_numbers_input.strip()
            if clean_str.startswith("["):
                selected_indices = json.loads(clean_str)
            else:
                selected_indices = [int(x.strip()) for x in clean_str.split(",")]
        elif isinstance(page_numbers_input, int):
            selected_indices = [page_numbers_input]
    except Exception as e:
        raise ValueError(f"Invalid pageNumbers format: {page_numbers_input} | Error: {e}")
    
    Actor.log.info(f'Merging pages indices: {selected_indices}')
    
    # Process with PyMuPDF
    with fitz.open(stream=pdf_content, filetype="pdf") as src_doc:
        out_doc = fitz.open()
        
        pages_merged = 0
        for i in selected_indices:
            if 0 <= i < len(src_doc):
                out_doc.insert_pdf(src_doc, from_page=i, to_page=i)
                pages_merged += 1
            else:
                Actor.log.warning(f'Page {i} out of bounds (total: {len(src_doc)})')
        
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
            key = 'OUTPUT_PDF' 
            
            await Actor.set_value(key, output_stream.getvalue(), content_type='application/pdf')
            
            # --- FIX: Get Store ID via os.getenv ---
            store_id = os.getenv('APIFY_DEFAULT_KEY_VALUE_STORE_ID')
            
            result['mergedPdfKey'] = key
            # Construct URL