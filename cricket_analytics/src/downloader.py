"""
Download cricket data from Cricsheet and other sources
"""
import os
import requests
import zipfile
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin
import time

logger = logging.getLogger(__name__)

class CricsheetDownloader:
    """Downloads and manages Cricsheet data"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # Cricsheet URLs
        self.base_url = "https://cricsheet.org/downloads/"
        self.formats = {
            'test': 'tests.zip',
            'odi': 'odis.zip', 
            't20i': 't20is.zip',
            't20': 't20s.zip',
            'hundred': 'hundred.zip'
        }
        
        # Rate limiting
        self.request_delay = 1.0  # seconds between requests
        
    def download_file(self, url: str, filename: str, force_download: bool = False) -> bool:
        """Download a file from URL"""
        filepath = self.data_dir / filename
        
        if filepath.exists() and not force_download:
            logger.info(f"File {filename} already exists, skipping download")
            return True
        
        try:
            logger.info(f"Downloading {filename} from {url}")
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.info(f"Successfully downloaded {filename}")
            time.sleep(self.request_delay)  # Rate limiting
            return True
            
        except Exception as e:
            logger.error(f"Error downloading {filename}: {e}")
            return False
    
    def extract_zip(self, zip_filename: str, extract_to: str = None) -> bool:
        """Extract a zip file"""
        zip_path = self.data_dir / zip_filename
        extract_path = self.data_dir / (extract_to or zip_filename.replace('.zip', ''))
        
        if not zip_path.exists():
            logger.error(f"Zip file {zip_filename} not found")
            return False
        
        try:
            extract_path.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_path)
            
            logger.info(f"Successfully extracted {zip_filename} to {extract_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error extracting {zip_filename}: {e}")
            return False
    
    def download_format_data(self, format_name: str, force_download: bool = False) -> bool:
        """Download data for a specific format"""
        if format_name not in self.formats:
            logger.error(f"Unknown format: {format_name}")
            return False
        
        zip_filename = self.formats[format_name]
        url = urljoin(self.base_url, zip_filename)
        
        # Download zip file
        if not self.download_file(url, zip_filename, force_download):
            return False
        
        # Extract zip file
        return self.extract_zip(zip_filename, format_name)
    
    def download_all_formats(self, force_download: bool = False) -> Dict[str, bool]:
        """Download data for all formats"""
        results = {}
        
        for format_name in self.formats:
            logger.info(f"Processing format: {format_name}")
            results[format_name] = self.download_format_data(format_name, force_download)
            
        return results
    
    def get_yaml_files(self, format_name: str) -> List[Path]:
        """Get list of YAML files for a format"""
        format_dir = self.data_dir / format_name
        
        if not format_dir.exists():
            logger.warning(f"Format directory {format_name} not found")
            return []
        
        yaml_files = list(format_dir.glob("*.yaml"))
        logger.info(f"Found {len(yaml_files)} YAML files for {format_name}")
        return yaml_files
    
    def get_all_yaml_files(self) -> Dict[str, List[Path]]:
        """Get all YAML files organized by format"""
        all_files = {}
        
        for format_name in self.formats:
            all_files[format_name] = self.get_yaml_files(format_name)
        
        return all_files
    
    def download_people_data(self, force_download: bool = False) -> bool:
        """Download people.csv file with player information"""
        url = urljoin(self.base_url, "people.csv")
        return self.download_file(url, "people.csv", force_download)
    
    def get_people_file(self) -> Optional[Path]:
        """Get path to people.csv file"""
        people_file = self.data_dir / "people.csv"
        return people_file if people_file.exists() else None

def setup_data_directories():
    """Create necessary data directories"""
    directories = [
        "data",
        "data/test",
        "data/odi", 
        "data/t20i",
        "data/t20",
        "data/hundred",
        "logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)