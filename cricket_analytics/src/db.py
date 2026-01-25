"""
Database connection and utility functions for cricket analytics
"""
import os
import logging
import psycopg2
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self, 
                 host: str = None,
                 database: str = None, 
                 user: str = None,
                 password: str = None,
                 port: int = None):
        # Use environment variables or provided parameters
        self.host = host or os.getenv('DB_HOST', 'localhost')
        self.database = database or os.getenv('DB_DATABASE', 'postgres')
        self.user = user or os.getenv('DB_USER', 'postgres')
        self.password = password or os.getenv('DB_PASSWORD', '')
        self.port = port or int(os.getenv('DB_PORT', '5432'))
        
        # Create SQLAlchemy engine
        self.connection_string = f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
        self.engine = create_engine(self.connection_string, echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
    @contextmanager
    def get_connection(self):
        """Get a raw psycopg2 connection"""
        conn = None
        try:
            conn = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port=self.port
            )
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    @contextmanager
    def get_session(self):
        """Get a SQLAlchemy session"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def execute_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Execute a query and return results as list of dictionaries"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params or {})
                if cursor.description:
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    return [dict(zip(columns, row)) for row in rows]
                return []
    
    def execute_script(self, script_path: str) -> bool:
        """Execute a SQL script file"""
        try:
            with open(script_path, 'r', encoding='utf-8') as file:
                script = file.read()
            
            # Split script into individual statements
            statements = [stmt.strip() for stmt in script.split(';') if stmt.strip()]
            
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    for statement in statements:
                        if statement and not statement.startswith('--'):
                            try:
                                cursor.execute(statement)
                            except Exception as e:
                                logger.warning(f"Statement failed (continuing): {e}")
                                logger.debug(f"Failed statement: {statement[:100]}...")
                    conn.commit()
            
            logger.info(f"Successfully executed script: {script_path}")
            return True
        except Exception as e:
            logger.error(f"Error executing script {script_path}: {e}")
            return False
    
    def find_or_create_player(self, name: str, country: str = None, role: str = None, source: str = 'cricsheet') -> int:
        """Find existing player or create new one"""
        query = "SELECT find_or_create_player(%s, %s, %s, %s)"
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (name, country, role, source))
                result = cursor.fetchone()
                conn.commit()
                return result[0] if result else None
    
    def find_or_create_team(self, name: str, source: str = 'cricsheet') -> int:
        """Find existing team or create new one"""
        query = "SELECT find_or_create_team(%s, %s)"
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (name, source))
                result = cursor.fetchone()
                conn.commit()
                return result[0] if result else None
    
    def find_or_create_venue(self, name: str, city: str = None, country: str = None) -> int:
        """Find existing venue or create new one"""
        query = "SELECT find_or_create_venue(%s, %s, %s)"
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (name, city, country))
                result = cursor.fetchone()
                conn.commit()
                return result[0] if result else None
    
    def get_match_format_id(self, format_name: str) -> Optional[int]:
        """Get format ID by name"""
        try:
            query = "SELECT format_id FROM match_formats WHERE format_name = %s"
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (format_name,))
                    result = cursor.fetchone()
                    return result[0] if result else None
        except Exception as e:
            logger.warning(f"Could not get format ID for {format_name}: {e}")
            return None
    
    def match_exists(self, cricsheet_id: str = None, date=None, team1_id: int = None, team2_id: int = None) -> bool:
        """Check if match already exists"""
        if cricsheet_id:
            query = "SELECT 1 FROM matches WHERE cricsheet_id = %s"
            params = (cricsheet_id,)
        else:
            query = """
            SELECT 1 FROM matches 
            WHERE match_date = %s 
            AND ((team1 = %s AND team2 = %s) OR (team1 = %s AND team2 = %s))
            """
            params = (date, team1_id, team2_id, team2_id, team1_id)
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchone() is not None
    
    def insert_match(self, match_data: Dict[str, Any]) -> int:
        """Insert a new match and return match_id"""
        query = """
        INSERT INTO matches (
            match_date, team1, team2, venue, venue_id, format_id, 
            cricsheet_id, season, series_name, match_number, data_source_id
        ) VALUES (
            %(match_date)s, %(team1)s, %(team2)s, %(venue)s, %(venue_id)s, %(format_id)s,
            %(cricsheet_id)s, %(season)s, %(series_name)s, %(match_number)s, %(data_source_id)s
        ) RETURNING match_id
        """
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, match_data)
                    result = cursor.fetchone()
                    conn.commit()
                    return result[0] if result else None
        except Exception as e:
            logger.error(f"Error inserting match: {e}")
            # Try simpler insert without RETURNING clause
            try:
                # Get next available match ID
                with self.get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute("SELECT COALESCE(MAX(match_id), 0) + 1 FROM matches")
                        new_id = cursor.fetchone()[0]
                        
                        # Insert with explicit ID
                        simple_query = """
                        INSERT INTO matches (
                            match_id, match_date, team1, team2, venue, cricsheet_id, 
                            season, series_name, data_source_id
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        """
                        
                        cursor.execute(simple_query, (
                            new_id,
                            match_data.get('match_date'),
                            match_data.get('team1'),
                            match_data.get('team2'),
                            match_data.get('venue'),
                            match_data.get('cricsheet_id'),
                            match_data.get('season'),
                            match_data.get('series_name'),
                            match_data.get('data_source_id', 1)
                        ))
                        conn.commit()
                        return new_id
            except Exception as e2:
                logger.error(f"Error with simple insert: {e2}")
                return None
    
    def get_data_source_id(self, source_name: str) -> Optional[int]:
        """Get data source ID by name"""
        try:
            query = "SELECT source_id FROM data_sources WHERE source_name = %s"
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, (source_name,))
                    result = cursor.fetchone()
                    return result[0] if result else None
        except Exception as e:
            logger.warning(f"Could not get data source ID for {source_name}: {e}")
            return None
    
    def get_stats(self) -> Dict[str, int]:
        """Get basic statistics about the database"""
        stats = {}
        tables = ['players', 'teams', 'matches', 'venues']
        
        # Add deliveries table if it exists
        try:
            result = self.execute_query("SELECT COUNT(*) as count FROM deliveries")
            stats['deliveries'] = result[0]['count'] if result else 0
            tables.append('deliveries')
        except:
            pass
        
        for table in ['players', 'teams', 'matches', 'venues']:
            try:
                query = f"SELECT COUNT(*) as count FROM {table}"
                result = self.execute_query(query)
                stats[table] = result[0]['count'] if result else 0
            except:
                stats[table] = 0
        
        return stats

# Global database instance
db = DatabaseManager()