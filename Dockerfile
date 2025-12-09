# Use Apify's Python base image
FROM apify/actor-python:3.11

# Copy all source files
COPY . ./

# Install Python dependencies
RUN pip install -r requirements_apify.txt

# Run the main script
CMD ["python", "main.py"]