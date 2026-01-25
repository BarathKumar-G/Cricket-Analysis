"""
Parse cricket data from various sources (Cricsheet YAML, Wikipedia HTML, etc.)
"""
import yaml
import json
import logging
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import re

logger = logging.getLogger(__name__)

class CricsheetParser:
    """Parse Cricsheet YAML files"""
    
    def __init__(self):
        self.format_mapping = {
            'Test': 'Test',
            'ODI': 'ODI', 
            'T20I': 'T20I',
            'T20': 'T20',
            'IT20': 'T20I',
            'The Hundred': 'The Hundred'
        }
    
    def parse_yaml_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Parse a single Cricsheet YAML file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            return data
        except Exception as e:
            logger.error(f"Error parsing YAML file {file_path}: {e}")
            return None
    
    def extract_match_info(self, match_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic match information"""
        info = match_data.get('info', {})
        
        # Extract teams
        teams = info.get('teams', [])
        if len(teams) < 2:
            raise ValueError("Match must have at least 2 teams")
        
        # Extract dates
        dates = info.get('dates', [])
        match_date = dates[0] if dates else None
        
        # Extract venue
        venue_info = info.get('venue', '')
        city = info.get('city', '')
        
        # Extract format
        match_type = info.get('match_type', '')
        format_name = self.format_mapping.get(match_type, match_type)
        
        # Extract series info
        event = info.get('event', {})
        series_name = event.get('name', '') if isinstance(event, dict) else str(event)
        
        # Extract match number
        match_number = info.get('match_number')
        
        # Extract season
        season = info.get('season', '')
        
        return {
            'teams': teams,
            'match_date': match_date,
            'venue': venue_info,
            'city': city,
            'format_name': format_name,
            'series_name': series_name,
            'match_number': match_number,
            'season': season,
            'raw_info': info
        }
    
    def extract_innings_data(self, match_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract innings data from match"""
        innings_list = match_data.get('innings', [])
        parsed_innings = []
        
        for idx, innings in enumerate(innings_list):
            innings_number = idx + 1
            
            # Get team info
            team = innings.get('team', '')
            
            # Get overs data
            overs = innings.get('overs', [])
            
            # Calculate totals
            total_runs = 0
            total_wickets = 0
            total_balls = 0
            extras = 0
            
            # Parse deliveries
            deliveries = []
            
            for over_idx, over in enumerate(overs):
                over_number = over_idx + 1
                over_deliveries = over.get('deliveries', [])
                
                for ball_idx, delivery in enumerate(over_deliveries):
                    ball_number = ball_idx + 1
                    total_balls += 1
                    
                    # Extract delivery details
                    batsman = delivery.get('batsman', '')
                    non_striker = delivery.get('non_striker', '')
                    bowler = delivery.get('bowler', '')
                    
                    # Runs
                    runs = delivery.get('runs', {})
                    batsman_runs = runs.get('batsman', 0)
                    extras_runs = runs.get('extras', 0)
                    total_runs += batsman_runs + extras_runs
                    
                    if extras_runs > 0:
                        extras += extras_runs
                    
                    # Extras type
                    extras_info = delivery.get('extras', {})
                    extra_type = None
                    if extras_info:
                        extra_type = list(extras_info.keys())[0] if extras_info else None
                    
                    # Wickets
                    wickets = delivery.get('wickets', [])
                    wicket_info = None
                    if wickets:
                        wicket = wickets[0]  # Usually one wicket per delivery
                        total_wickets += 1
                        wicket_info = {
                            'player_out': wicket.get('player_out', ''),
                            'kind': wicket.get('kind', ''),
                            'fielders': wicket.get('fielders', [])
                        }
                    
                    delivery_data = {
                        'innings_number': innings_number,
                        'over_number': over_number,
                        'ball_number': ball_number,
                        'batting_team': team,
                        'striker': batsman,
                        'non_striker': non_striker,
                        'bowler': bowler,
                        'runs_scored': batsman_runs,
                        'extras': extras_runs,
                        'extra_type': extra_type,
                        'wicket_info': wicket_info
                    }
                    
                    deliveries.append(delivery_data)
            
            # Calculate overs bowled
            total_overs = total_balls / 6.0
            
            innings_data = {
                'innings_number': innings_number,
                'batting_team': team,
                'total_runs': total_runs,
                'total_wickets': total_wickets,
                'total_overs': total_overs,
                'extras': extras,
                'deliveries': deliveries
            }
            
            parsed_innings.append(innings_data)
        
        return parsed_innings
    
    def extract_player_performances(self, innings_data: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Extract individual player performances from innings data"""
        performances = {}
        
        for innings in innings_data:
            deliveries = innings.get('deliveries', [])
            
            for delivery in deliveries:
                # Batting performance
                striker = delivery['striker']
                if striker not in performances:
                    performances[striker] = {
                        'batting': {'runs': 0, 'balls': 0, 'fours': 0, 'sixes': 0},
                        'bowling': {'runs_conceded': 0, 'wickets': 0, 'balls': 0, 'maidens': 0}
                    }
                
                performances[striker]['batting']['runs'] += delivery['runs_scored']
                performances[striker]['batting']['balls'] += 1
                
                if delivery['runs_scored'] == 4:
                    performances[striker]['batting']['fours'] += 1
                elif delivery['runs_scored'] == 6:
                    performances[striker]['batting']['sixes'] += 1
                
                # Bowling performance
                bowler = delivery['bowler']
                if bowler not in performances:
                    performances[bowler] = {
                        'batting': {'runs': 0, 'balls': 0, 'fours': 0, 'sixes': 0},
                        'bowling': {'runs_conceded': 0, 'wickets': 0, 'balls': 0, 'maidens': 0}
                    }
                
                performances[bowler]['bowling']['runs_conceded'] += delivery['runs_scored'] + delivery['extras']
                performances[bowler]['bowling']['balls'] += 1
                
                if delivery['wicket_info']:
                    performances[bowler]['bowling']['wickets'] += 1
        
        return performances

def clean_player_name(name: str) -> str:
    """Clean and standardize player names"""
    if not name:
        return ""
    
    # Remove extra whitespace
    name = re.sub(r'\s+', ' ', name.strip())
    
    # Handle common name variations
    name = name.replace('Mohammad', 'Mohammed')
    name = name.replace('Muhammed', 'Mohammed')
    
    return name

def clean_team_name(name: str) -> str:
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
        'Netherlands': 'Netherlands'
    }
    
    return team_mappings.get(name, name)