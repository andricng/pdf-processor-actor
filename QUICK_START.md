# PDF Processor Apify Actor - Quick Setup Guide

## 📦 Package Contents

You now have all the files needed to deploy your PDF processor to Apify:

### Core Files
- **main.py** - Apify Actor wrapper (handles Apify-specific integration)
- **app.py** - Your original FastAPI application
- **requirements_apify.txt** - Python dependencies including Apify SDK
- **Dockerfile** - Container configuration for Apify

### Configuration Files
- **actor.json** - Main actor configuration
- **apify_input_schema.json** - Input validation schema
- **apify_output_schema.json** - Output format schema
- **sample_inputs.json** - Test examples

### Integration Examples
- **n8n_workflow_example.json** - n8n workflow using Apify API
- **n8n_direct_api_workflow.json** - n8n workflow for direct FastAPI calls

### Testing & Documentation
- **test_local.py** - Local testing script
- **README.md** - Complete deployment documentation

## 🚀 Quick Start

### Step 1: Test Locally
```bash
# Install dependencies
pip install -r requirements_apify.txt

# Run local tests
python test_local.py
```

### Step 2: Deploy to Apify
```bash
# Using Apify CLI
apify login
apify push

# Or push to GitHub and connect via Apify Console
```

### Step 3: Test on Apify
Use these test inputs in Apify Console:

**Extract Text from PDF:**
```json
{
  "action": "extract-text",
  "pdfUrl": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
}
```

**Convert HTML to PDF:**
```json
{
  "action": "html-to-pdf",
  "html": "<html><head><title>Test</title></head><body><h1>Hello World</h1><p>This HTML will be converted to PDF.</p></body></html>",
  "saveToKeyValueStore": true
}
```

**Convert URL to PDF:**
```json
{
  "action": "url-to-pdf", 
  "pdfUrl": "https://example.com",
  "saveToKeyValueStore": true
}
```

## 💰 Monetization Options

Since you have a tiered pricing service (RM 29/99/299):

### 1. **Public Actor with Credits**
- Set your actor as "Paid" in Apify Console
- Configure pricing per run (e.g., $0.01-$0.10)
- Users pay per use with Apify credits

### 2. **Private Actor with API Keys**
- Keep actor private
- Provide API keys to your paid customers
- Control access through your existing pricing tiers

### 3. **Hybrid Model**
- Free tier: Limited pages (e.g., 10 pages/month)
- Paid tiers: Map to your RM 29/99/299 plans
- Use Apify's billing integration

## 🔗 Integration with Your Services

### For Insurance Policy Analysis
```javascript
// Call from your insurance analysis tool
const analyzePolicyPDF = async (pdfUrl) => {
  const response = await fetch('https://api.apify.com/v2/acts/YOUR_USERNAME~pdf-processor/runs', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${APIFY_TOKEN}`
    },
    body: JSON.stringify({
      action: 'extract-text',
      pdfUrl: pdfUrl
    })
  });
  
  // Process extracted text with your analysis logic
  const extractedData = await getResults(response.data.id);
  return analyzeInsuranceContent(extractedData);
};

// Convert insurance forms/reports to PDF
const convertInsuranceFormToPDF = async (htmlContent) => {
  const response = await fetch('https://api.apify.com/v2/acts/YOUR_USERNAME~pdf-processor/runs', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${APIFY_TOKEN}`
    },
    body: JSON.stringify({
      action: 'html-to-pdf',
      html: htmlContent,
      saveToKeyValueStore: true
    })
  });
  
  return response.data;
};
```

### For n8n Automation
1. Import the provided n8n workflow JSON
2. Configure Apify credentials
3. Connect to your existing automation flows
4. Process PDFs at scale

## 📊 Performance Metrics

Expected performance on Apify:
- **Text Extraction**: ~1-2 seconds per 10 pages
- **Page Merging**: ~0.5-1 second per 10 pages  
- **HTML to PDF**: ~2-3 seconds per page (depends on complexity)
- **URL to PDF**: ~3-5 seconds per page (depends on page load time)
- **Memory Usage**: 256-512 MB typical (increased due to Chrome/Playwright)
- **Cost**: ~$0.001-0.003 per PDF page processed

## 🎯 Next Steps

1. **Enhance Features**
   - Add OCR support for scanned PDFs
   - Implement table extraction
   - Add form field extraction

2. **Optimize for Scale**
   - Implement caching for repeated PDFs
   - Add batch processing endpoint
   - Create webhook notifications

3. **Monetize**
   - Set up usage tracking
   - Implement rate limiting per tier
   - Add premium features (OCR, translation, etc.)

## 📞 Support

- Apify Documentation: https://docs.apify.com
- Actor Development: https://docs.apify.com/academy/getting-started
- API Reference: https://docs.apify.com/api/v2

---

Ready to deploy! Your PDF processor will be available at:
`https://api.apify.com/v2/acts/YOUR_USERNAME~pdf-processor`
