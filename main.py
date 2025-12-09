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

async def main():
    async with Actor:
        # Get input
        actor_input = await Actor.get_input() or {}
        
        operation = actor_input.get('operation', 'extract-text')
        pdf_url = actor_input.get('pdfUrl')
        pdf_base64 = actor_input.get('pdfBase64')
        page_numbers = actor_input.get('pageNumbers', '')
        save_to_kvs = actor_input.get('saveToKeyValueStore', True)
        
        Actor.log.info(f'Starting {operation} operation...')
        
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
            elif operation == 'merge-pages':
                result = await merge_pages(pdf_content, page_numbers, save_to_kvs)
            else:
                raise ValueError(f'Unknown operation: {operation}')
            
            # Save to dataset
            await Actor.push_data({
                'operation': operation,
                'status': 'success',
                **result
            })
            
            Actor.log.info(f'Operation {operation} completed successfully')
            
        except Exception as e:
            Actor.log.error(f'Error: {str(e)}')
            await Actor.push_data({
                'operation': operation,
                'status': 'error',
                'error': str(e)
            })
            raise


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


async def merge_pages(pdf_content, page_numbers_str, save_to_kvs):
    """Merge selected pages into a new PDF"""
    
    # Parse page numbers
    try:
        if page_numbers_str.startswith("["):
            selected_indices = json.loads(page_numbers_str)
        else:
            selected_indices = [int(x.strip()) for x in page_numbers_str.split(",")]
    except:
        raise ValueError(f"Invalid page_numbers format: {page_numbers_str}")
    
    Actor.log.info(f'Merging pages: {selected_indices}')
    
    # Process with PyMuPDF
    with fitz.open(stream=pdf_content, filetype="pdf") as src_doc:
        # Create a new empty PDF
        out_doc = fitz.open()
        
        # Copy only the selected pages
        pages_merged = 0
        for i in selected_indices:
            if i < len(src_doc):
                out_doc.insert_pdf(src_doc, from_page=i, to_page=i)
                pages_merged += 1
            else:
                Actor.log.warning(f'Page {i} not found in document (total pages: {len(src_doc)})')
        
        # Save to memory buffer
        output_stream = io.BytesIO()
        out_doc.save(output_stream)
        output_stream.seek(0)
        
        result = {
            'totalPages': len(src_doc),
            'processedPages': pages_merged
        }
        
        # Save to Key-Value Store if requested
        if save_to_kvs:
            key = f'merged_pdf_{Actor.get_env().actor_run_id}.pdf'
            await Actor.set_value(key, output_stream.getvalue(), content_type='application/pdf')
            result['mergedPdfKey'] = key
            result['mergedPdfUrl'] = f'https://api.apify.com/v2/key-value-stores/{Actor.get_env().default_key_value_store_id}/records/{key}'
            Actor.log.info(f'Saved merged PDF to Key-Value Store: {key}')
        
        return result


if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
