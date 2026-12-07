# Use an official Python runtime as a parent image
FROM python:3.12-slim

# Set the working directory in the container
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Copy the requirements file to the working directory
COPY requirements.txt .

# Install dependencies without caching packages in the image
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
COPY . .
RUN chmod +x entrypoint.sh

# Make port 8000 available to the world outside this container
EXPOSE 8000
CMD ["./entrypoint.sh"]