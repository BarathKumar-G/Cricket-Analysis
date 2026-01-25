"""
Cricket Data Synchronization Script
Simplified version that works with the existing database schema
"""
import os
import sys
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import time
from tqdm import tqdm

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# Import our modules
from db import db
from downloader import CricsheetDownloader, setup_data_directories
from parser import CricsheetParser
from mapper import mapper

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

class CricketSyncer:
    """Simplified cricket data syncer that works with existing schema"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.downloader = CricsheetDownloader(data_dir)
        self.parser = CricsheetParser()
        self.mapper = mapper
        self.db = db
        
        # Statistics
        self.stats = {
            'matches_processed': 0,
            'matches_inserted': 0,
            'matches_skipped': 0,
            'errors': 0
        }
    
    def setup_database(self) -> bool:
        """Setup database schema"""
        try:
            schema_file = Path(__file__).parent / 'schema.sql'
            if schema_file.exists():
                logger.info("Setting up database schema...")
                success = self.db.execute_script(str(schema_file))
                if success:
                    logger.info("Database schema setup completed")
                    return True
                else:
                    logger.error("Database schema setup failed")
                    return False
            else:
                logger.warning("Schema file not found, assuming database is already setup")
                return True
        except Exception as e:
            logger.error(f"Error setting up database: {e}")
            return False
    
    def get_or_create_player_simple(self, name: str, country: str = None, role: str = None) -> int:
        """Simple player creation without complex SQL functions"""
        try:
            # First try to find existing player
            query = "SELECT player_id FROM players WHERE LOWER(name) = LOWER(%s) LIMIT 1"
            with self.db.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (name,))
                    result = cursor.fetchone()
                    
                    if result:
                        return result[0]
                    
                    # Create new player
                    cursor.execute("SELECT COALESCE(MAX(player_id), 0) + 1 FROM players")
                    new_id = cursor.fetchone()[0]
                    
                    cursor.execute("""
                        INSERT INTO players (player_id, name, country, role, data_source_id)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (new_id, name, country, role, 1))  # 1 = cricsheet source
                    
                    conn.commit()
                    return new_id
        except Exception as e:
            logger.error(f"Error creating player {name}: {e}")
            return None
    
    def get_or_create_team_simple(self, name: str) -> int:
        """Simple team creation without complex SQL functions"""
        try:
            # First try to find existing team
            query = "SELECT team_id FROM teams WHERE LOWER(team_name) = LOWER(%s) LIMIT 1"
            with self.db.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (name,))
                    result = cursor.fetchone()
                    
                    if result:
                        return result[0]
                    
                    # Create new team
                    cursor.execute("SELECT COALESCE(MAX(team_id), 0) + 1 FROM teams")
                    new_id = cursor.fetchone()[0]
                    
                    cursor.execute("""
                        INSERT INTO teams (team_id, team_name, data_source_id)
                        VALUES (%s, %s, %s)
                    """, (new_id, name, 1))  # 1 = cricsheet source
                    
                    conn.commit()
                    return new_id
        except Exception as e:
            logger.error(f"Error creating team {name}: {e}")
            return None
    
    def process_match_simple(self, yaml_file: Path) -> bool:
        """Process a single match file with simplified logic"""
        try:
            self.stats['matches_processed'] += 1
            
            # Parse YAML file
            match_data = self.parser.parse_yaml_file(yaml_file)
            if not match_data:
                logger.warning(f"Failed to parse {yaml_file}")
                return False
            
            # Extract match information
            match_info = self.parser.extract_match_info(match_data)
            
            # Get team IDs
            teams = match_info.get('teams', [])
            if len(teams) < 2:
                logger.warning(f"Match {yaml_file} has less than 2 teams")
                return False
            
            team1_id = self.get_or_create_team_simple(teams[0])
            team2_id = self.get_or_create_team_simple(teams[1])
            
            if not team1_id or not team2_id:
                logger.error(f"Failed to get team IDs for {yaml_file}")
                return False
            
            # Check if match already exists
            cricsheet_id = yaml_file.stem
            if self.db.match_exists(cricsheet_id=cricsheet_id):
                logger.debug(f"Match {cricsheet_id} already exists, skipping")
                self.stats['matches_skipped'] += 1
                return True
            
            # Parse date
            match_date = match_info.get('match_date')
            if isinstance(match_date, str):
                try:
                    match_date = datetime.strptime(match_date, '%Y-%m-%d').date()
                except:
                    match_date = None
            
            # Insert match
            match_data_to_insert = {
                'match_date': match_date,
                'team1': team1_id,
                'team2': team2_id,
                'venue': match_info.get('venue', ''),
                'venue_id': None,
                'format_id': None,
                'cricsheet_id': cricsheet_id,
                'season': match_info.get('season', ''),
                'series_name': match_info.get('series_name', ''),
                'match_number': match_info.get('match_number'),
                'data_source_id': 1  # cricsheet
            }
            
            match_id = self.db.insert_match(match_data_to_insert)
            if not match_id:
                logger.error(f"Failed to insert match from {yaml_file}")
                return False
            
            self.stats['matches_inserted'] += 1
            logger.info(f"Successfully inserted match {match_id} from {yaml_file}")
            
            # Process innings data for backward compatibility
            innings_data = self.parser.extract_innings_data(match_data)
            if innings_data:
                performances = self.parser.extract_player_performances(innings_data)
                
                # Insert player performances into innings table
                for player_name, performance in performances.items():
                    try:
                        player_id = self.get_or_create_player_simple(player_name)
                        if not player_id:
                            continue
                        
                        batting = performance.get('batting', {})
                        bowling = performance.get('bowling', {})
                        
                        # Only create innings record if player actually participated
                        if batting.get('balls', 0) > 0 or bowling.get('balls', 0) > 0:
                            # Calculate bowling overs
                            bowling_balls = bowling.get('balls', 0)
                            overs = bowling_balls // 6 + (bowling_balls % 6) / 10.0
                            
                            performance_data = {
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
                            
                            # Insert into innings table
                            query = """
                            INSERT INTO innings (
                                match_id, player_id, runs, balls_faced, fours, sixes,
                                runs_conceded, wickets, overs, maidens
                            ) VALUES (
                                %(match_id)s, %(player_id)s, %(runs)s, %(balls_faced)s, %(fours)s, %(sixes)s,
                                %(runs_conceded)s, %(wickets)s, %(overs)s, %(maidens)s
                            ) ON CONFLICT (match_id, player_id) DO UPDATE SET
                                runs = EXCLUDED.runs,
                                balls_faced = EXCLUDED.balls_faced,
                                fours = EXCLUDED.fours,
                                sixes = EXCLUDED.sixes,
                                runs_conceded = EXCLUDED.runs_conceded,
                                wickets = EXCLUDED.wickets,
                                overs = EXCLUDED.overs,
                                maidens = EXCLUDED.maidens
                            """
                            
                            with self.db.get_connection() as conn:
                                with conn.cursor() as cursor:
                                    cursor.execute(query, performance_data)
                                    conn.commit()
                    
                    except Exception as e:
                        logger.error(f"Error inserting performance for {player_name}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing match file {yaml_file}: {e}")
            self.stats['errors'] += 1
            return False
    
    def sync_data(self, limit: int = None, download: bool = True) -> bool:
        """Sync cricket data with simplified approach"""
        logger.info("Starting cricket data sync...")
        
        try:
            # Setup database schema
            if not self.setup_database():
                logger.error("Database setup failed")
                return False
            
            # Setup data directories
            setup_data_directories()
            
            # Download data if requested
            if download:
                logger.info("Downloading Cricsheet data...")
                results = self.downloader.download_all_formats()
                
                for format_name, success in results.items():
                    if success:
                        logger.info(f"Successfully downloaded {format_name} data")
                    else:
                        logger.warning(f"Failed to download {format_name} data")
            
            # Get YAML files
            all_files = self.downloader.get_all_yaml_files()
            yaml_files = []
            for files in all_files.values():
                yaml_files.extend(files)
            
            if not yaml_files:
                logger.warning("No YAML files found")
                return False
            
            # Apply limit if specified
            if limit:
                yaml_files = yaml_files[:limit]
            
            logger.info(f"Processing {len(yaml_files)} YAML files...")
            
            # Process files with progress bar
            with tqdm(total=len(yaml_files), desc="Processing matches") as pbar:
                for yaml_file in yaml_files:
                    try:
                        self.process_match_simple(yaml_file)
                        pbar.set_postfix({
                            'processed': self.stats['matches_processed'],
                            'inserted': self.stats['matches_inserted'],
                            'errors': self.stats['errors']
                        })
                    except Exception as e:
                        logger.error(f"Error processing {yaml_file}: {e}")
                        self.stats['errors'] += 1
                    
                    pbar.update(1)
            
            # Print statistics
            logger.info("=== SYNC STATISTICS ===")
            logger.info(f"Matches processed: {self.stats['matches_processed']}")
            logger.info(f"Matches inserted: {self.stats['matches_inserted']}")
            logger.info(f"Matches skipped: {self.stats['matches_skipped']}")
            logger.info(f"Errors: {self.stats['errors']}")
            
            # Get database statistics
            db_stats = self.db.get_stats()
            logger.info("=== DATABASE STATISTICS ===")
            for table, count in db_stats.items():
                logger.info(f"{table}: {count} records")
            
            logger.info("Sync completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Sync failed: {e}")
            return False

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Cricket Data Sync")
    parser.add_argument("--limit", type=int, help="Limit number of matches to process")
    parser.add_argument("--no-download", action="store_true", help="Skip downloading data")
    args = parser.parse_args()
    
    # Create syncer
    syncer = CricketSyncer()
    
    # Run sync
    success = syncer.sync_data(limit=args.limit, download=not args.no_download)
    
    if success:
        logger.info("✅ Sync completed successfully!")
        sys.exit(0)
    else:
        logger.error("❌ Sync failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()