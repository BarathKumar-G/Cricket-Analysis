"""
Map parsed cricket data to database schema
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, date
import re
from pathlib import Path
from db import db

logger = logging.getLogger(__name__)

class CricketDataMapper:
    """Maps parsed cricket data to database schema"""
    
    def __init__(self):
        self.db = db
        
        # Cache for frequently accessed data
        self.player_cache = {}
        self.team_cache = {}
        self.venue_cache = {}
        self.format_cache = {}
        
        # Initialize caches
        self._load_caches()
    
    def _load_caches(self):
        """Load frequently accessed data into cache"""
        try:
            # Load format cache - only if table exists
            try:
                formats = self.db.execute_query("SELECT format_id, format_name FROM match_formats")
                self.format_cache = {f['format_name']: f['format_id'] for f in formats}
                logger.info(f"Loaded {len(self.format_cache)} formats into cache")
            except Exception as e:
                logger.warning(f"Could not load format cache (table may not exist yet): {e}")
                self.format_cache = {}
            
        except Exception as e:
            logger.error(f"Error loading caches: {e}")
            self.format_cache = {}
    
    def map_match_data(self, match_info: Dict[str, Any], file_path: str = None) -> Dict[str, Any]:
        """Map match information to database schema"""
        try:
            # Get team IDs
            teams = match_info.get('teams', [])
            if len(teams) < 2:
                raise ValueError("Match must have at least 2 teams")
            
            team1_id = self.get_or_create_team(teams[0])
            team2_id = self.get_or_create_team(teams[1])
            
            # Get venue ID
            venue_name = match_info.get('venue', '')
            city = match_info.get('city', '')
            venue_id = None
            if venue_name:
                venue_id = self.get_or_create_venue(venue_name, city)
            
            # Get format ID
            format_name = match_info.get('format_name', '')
            format_id = self.format_cache.get(format_name)
            
            # Parse date
            match_date = self.parse_date(match_info.get('match_date'))
            
            # Get data source ID
            data_source_id = self.db.get_data_source_id('cricsheet')
            
            # Create cricsheet ID from file path if available
            cricsheet_id = match_info.get('cricsheet_id')
            if not cricsheet_id and file_path:
                cricsheet_id = Path(file_path).stem
            
            mapped_data = {
                'match_date': match_date,
                'team1': team1_id,
                'team2': team2_id,
                'venue': venue_name,
                'venue_id': venue_id,
                'format_id': format_id,
                'cricsheet_id': cricsheet_id,
                'season': match_info.get('season', ''),
                'series_name': match_info.get('series_name', ''),
                'match_number': match_info.get('match_number'),
                'data_source_id': data_source_id
            }
            
            return mapped_data
            
        except Exception as e:
            logger.error(f"Error mapping match data: {e}")
            raise
    
    def map_player_performances(self, match_id: int, performances: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Map player performances to innings table (backward compatibility)"""
        mapped_performances = []
        
        try:
            for player_name, performance in performances.items():
                player_id = self.get_or_create_player(player_name)
                
                batting = performance.get('batting', {})
                bowling = performance.get('bowling', {})
                
                # Only create innings record if player actually participated
                if batting.get('balls', 0) > 0 or bowling.get('balls', 0) > 0:
                    # Calculate bowling overs
                    bowling_balls = bowling.get('balls', 0)
                    overs = bowling_balls // 6 + (bowling_balls % 6) / 10.0
                    
                    mapped_performance = {
                        'match_id': match_id,
                        'player_id': player_id,
                        'runs': batting.get('runs', 0),
                        'balls_faced': batting.get('balls', 0),
                        'fours': batting.get('fours', 0),
                        'sixes': batting.get('sixes', 0),
                        'runs_conceded': bowling.get('runs_conceded', 0),
                        'wickets': bowling.get('wickets', 0),
                        'overs': overs,
                        'maidens': bowling.get('maidens', 0)
                    }
                    
                    mapped_performances.append(mapped_performance)
            
            return mapped_performances
            
        except Exception as e:
            logger.error(f"Error mapping player performances: {e}")
            raise
    
    def get_or_create_player(self, player_name: str, country: str = None, role: str = None) -> int:
        """Get or create player, with caching"""
        if not player_name:
            raise ValueError("Player name cannot be empty")
        
        # Clean player name
        clean_name = self.clean_player_name(player_name)
        
        # Check cache first
        cache_key = clean_name.lower()
        if cache_key in self.player_cache:
            return self.player_cache[cache_key]
        
        # Use database function
        player_id = self.db.find_or_create_player(clean_name, country, role, 'cricsheet')
        
        # Cache the result
        self.player_cache[cache_key] = player_id
        
        return player_id
    
    def get_or_create_team(self, team_name: str) -> int:
        """Get or create team, with caching"""
        if not team_name:
            raise ValueError("Team name cannot be empty")
        
        # Clean team name
        clean_name = self.clean_team_name(team_name)
        
        # Check cache first
        cache_key = clean_name.lower()
        if cache_key in self.team_cache:
            return self.team_cache[cache_key]
        
        # Use database function
        team_id = self.db.find_or_create_team(clean_name, 'cricsheet')
        
        # Cache the result
        self.team_cache[cache_key] = team_id
        
        return team_id
    
    def get_or_create_venue(self, venue_name: str, city: str = None, country: str = None) -> int:
        """Get or create venue, with caching"""
        if not venue_name:
            raise ValueError("Venue name cannot be empty")
        
        # Check cache first
        cache_key = f"{venue_name.lower()}|{city or ''}|{country or ''}"
        if cache_key in self.venue_cache:
            return self.venue_cache[cache_key]
        
        # Use database function
        venue_id = self.db.find_or_create_venue(venue_name, city, country)
        
        # Cache the result
        self.venue_cache[cache_key] = venue_id
        
        return venue_id
    
    def clean_player_name(self, name: str) -> str:
        """Clean and standardize player names"""
        if not name:
            return ""
        
        # Remove extra whitespace
        name = re.sub(r'\s+', ' ', name.strip())
        
        # Handle common name variations
        name = name.replace('Mohammad', 'Mohammed')
        name = name.replace('Muhammed', 'Mohammed')
        
        # Handle initials (e.g., "M.S. Dhoni" -> "MS Dhoni")
        name = re.sub(r'([A-Z])\.', r'\1', name)
        
        return name
    
    def clean_team_name(self, name: str) -> str:
        """Clean and standardize team names"""
        if not name:
            return ""
        
        # Remove extra whitespace
        name = re.sub(r'\s+', ' ', name.strip())
        
        # Handle common team name variations
        team_mappings = {
            'England': 'England',
            'Australia': 'Australia', 
            'India': 'India',
            'Pakistan': 'Pakistan',
            'South Africa': 'South Africa',
            'New Zealand': 'New Zealand',
            'Sri Lanka': 'Sri Lanka',
            'West Indies': 'West Indies',
            'Bangladesh': 'Bangladesh',
            'Zimbabwe': 'Zimbabwe',
            'Afghanistan': 'Afghanistan',
            'Ireland': 'Ireland',
            'Scotland': 'Scotland',
            'Netherlands': 'Netherlands',
            'UAE': 'United Arab Emirates',
            'USA': 'United States'
        }
        
        return team_mappings.get(name, name)
    
    def parse_date(self, date_str: Any) -> Optional[date]:
        """Parse date from various formats"""
        if not date_str:
            return None
        
        # If it's already a date object
        if isinstance(date_str, date):
            return date_str
        
        # If it's a datetime object
        if isinstance(date_str, datetime):
            return date_str.date()
        
        # If it's a string, try to parse it
        if isinstance(date_str, str):
            try:
                # Try common date formats
                for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d']:
                    try:
                        return datetime.strptime(date_str, fmt).date()
                    except ValueError:
                        continue
                
                # If no format worked, log and return None
                logger.warning(f"Could not parse date: {date_str}")
                return None
                
            except Exception as e:
                logger.error(f"Error parsing date {date_str}: {e}")
                return None
        
        return None

# Global mapper instance
mapper = CricketDataMapper()