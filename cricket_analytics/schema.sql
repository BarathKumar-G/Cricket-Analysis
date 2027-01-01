-- Cricket Analytics Database Schema
-- Complete schema with original tables and extensions for Cricsheet/Wikipedia data
-- Maintains backward compatibility with existing Streamlit dashboard

-- =====================================================
-- ORIGINAL SCHEMA (BACKWARD COMPATIBLE)
-- =====================================================

-- Create tables
CREATE TABLE IF NOT EXISTS players (
    player_ID INTEGER PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Country VARCHAR(50),
    Role VARCHAR(50),
    -- Extended columns for Cricsheet/Wikipedia data
    cricsheet_id VARCHAR(100),
    birth_date DATE,
    birth_place VARCHAR(200),
    batting_style VARCHAR(50),
    bowling_style VARCHAR(50),
    debut_date DATE,
    data_source_id INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS coaches (
    coach_ID INTEGER PRIMARY KEY,
    coach_name VARCHAR(30) NOT NULL,
    experience INTEGER,
    rating NUMERIC(2,1),
    -- Extended columns
    country VARCHAR(50),
    birth_date DATE,
    data_source_id INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS teams (
    team_id INTEGER PRIMARY KEY,
    team_name VARCHAR(200) NOT NULL,
    team_captain INTEGER,
    team_coach INTEGER,
    win_rate NUMERIC(8,2),
    -- Extended columns
    cricsheet_id VARCHAR(100),
    full_name VARCHAR(200),
    founded_year INTEGER,
    data_source_id INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (team_captain) REFERENCES players(player_ID),
    FOREIGN KEY (team_coach) REFERENCES coaches(coach_id)
);

CREATE TABLE IF NOT EXISTS matches (
    Match_ID INTEGER PRIMARY KEY,
    Match_Date DATE NOT NULL,
    Team1 INTEGER NOT NULL,
    Team2 INTEGER NOT NULL,
    Venue VARCHAR(250),
    -- Extended columns
    format_id INTEGER,
    venue_id INTEGER,
    cricsheet_id VARCHAR(100),
    season VARCHAR(20),
    series_name VARCHAR(200),
    match_number INTEGER,
    data_source_id INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (Team1) REFERENCES teams(team_id),
    FOREIGN KEY (Team2) REFERENCES teams(team_id)
);

CREATE TABLE IF NOT EXISTS batsman (
    Player_ID INTEGER PRIMARY KEY,
    Runs INTEGER DEFAULT 0,
    Fours INTEGER DEFAULT 0,
    Sixes INTEGER DEFAULT 0,
    centuries INTEGER DEFAULT 0,
    half_centuries INTEGER DEFAULT 0,
    double_centuries INTEGER DEFAULT 0,
    innings INTEGER DEFAULT 0,
    average NUMERIC(8,2),
    best_score INTEGER,
    strike_rate NUMERIC(8,2),
    motm INTEGER DEFAULT 0,
    FOREIGN KEY (Player_ID) REFERENCES players(player_ID)
);

CREATE TABLE IF NOT EXISTS bowler (
    Player_ID INTEGER PRIMARY KEY,
    Wickets INTEGER DEFAULT 0,
    fifers INTEGER DEFAULT 0,
    economy NUMERIC(8,2),
    best VARCHAR(10),
    innings INTEGER DEFAULT 0,
    motm INTEGER DEFAULT 0,
    FOREIGN KEY (Player_ID) REFERENCES players(player_ID)
);

CREATE TABLE IF NOT EXISTS results (
    Match_ID INTEGER PRIMARY KEY,
    Winning_Team INTEGER,
    Result_Type VARCHAR(50),
    FOREIGN KEY (Winning_Team) REFERENCES teams(team_id),
    FOREIGN KEY (Match_ID) REFERENCES matches(Match_ID)
);

CREATE TABLE IF NOT EXISTS innings (
    Match_ID INTEGER,
    Player_ID INTEGER,
    Runs INTEGER DEFAULT 0,
    Balls_Faced INTEGER DEFAULT 0,
    Fours INTEGER DEFAULT 0,
    Sixes INTEGER DEFAULT 0,
    runs_conceded INTEGER DEFAULT 0,
    wickets INTEGER DEFAULT 0,
    overs NUMERIC(5,1) DEFAULT 0,
    maidens INTEGER DEFAULT 0,
    PRIMARY KEY (Match_ID, Player_ID),
    FOREIGN KEY (Match_ID) REFERENCES matches(Match_ID),
    FOREIGN KEY (Player_ID) REFERENCES players(player_ID)
);

-- =====================================================
-- EXTENDED TABLES FOR CRICSHEET/WIKIPEDIA DATA
-- =====================================================

-- Match formats (Test, ODI, T20I, etc.)
CREATE TABLE IF NOT EXISTS match_formats (
    format_id SERIAL PRIMARY KEY,
    format_name VARCHAR(20) NOT NULL UNIQUE,
    max_overs INTEGER,
    max_innings INTEGER DEFAULT 2,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Venues with detailed information
CREATE TABLE IF NOT EXISTS venues (
    venue_id SERIAL PRIMARY KEY,
    venue_name VARCHAR(200) NOT NULL,
    city VARCHAR(100),
    country VARCHAR(100),
    capacity INTEGER,
    established_year INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(venue_name, city, country)
);

-- Player aliases for name resolution
CREATE TABLE IF NOT EXISTS player_aliases (
    alias_id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL,
    alias_name VARCHAR(200) NOT NULL,
    source VARCHAR(50) DEFAULT 'cricsheet',
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (player_id) REFERENCES players(player_id),
    UNIQUE(alias_name, source)
);

-- Team aliases for historical team names
CREATE TABLE IF NOT EXISTS team_aliases (
    alias_id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL,
    alias_name VARCHAR(100) NOT NULL,
    source VARCHAR(50) DEFAULT 'cricsheet',
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (team_id) REFERENCES teams(team_id),
    UNIQUE(alias_name, source)
);

-- Data source tracking
CREATE TABLE IF NOT EXISTS data_sources (
    source_id SERIAL PRIMARY KEY,
    source_name VARCHAR(50) NOT NULL UNIQUE,
    source_url VARCHAR(500),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Ball-by-ball delivery data
CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id SERIAL PRIMARY KEY,
    match_id INTEGER NOT NULL,
    innings_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL,
    ball_number INTEGER NOT NULL,
    batting_team_id INTEGER NOT NULL,
    bowling_team_id INTEGER NOT NULL,
    striker_id INTEGER NOT NULL,
    non_striker_id INTEGER NOT NULL,
    bowler_id INTEGER NOT NULL,
    runs_scored INTEGER DEFAULT 0,
    extras INTEGER DEFAULT 0,
    extra_type VARCHAR(20),
    wicket_type VARCHAR(50),
    wicket_player_id INTEGER,
    fielder_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (batting_team_id) REFERENCES teams(team_id),
    FOREIGN KEY (bowling_team_id) REFERENCES teams(team_id),
    FOREIGN KEY (striker_id) REFERENCES players(player_id),
    FOREIGN KEY (non_striker_id) REFERENCES players(player_id),
    FOREIGN KEY (bowler_id) REFERENCES players(player_id),
    FOREIGN KEY (wicket_player_id) REFERENCES players(player_id),
    FOREIGN KEY (fielder_id) REFERENCES players(player_id),
    UNIQUE(match_id, innings_number, over_number, ball_number)
);

-- Match innings summary
CREATE TABLE IF NOT EXISTS match_innings (
    innings_id SERIAL PRIMARY KEY,
    match_id INTEGER NOT NULL,
    innings_number INTEGER NOT NULL,
    batting_team_id INTEGER NOT NULL,
    bowling_team_id INTEGER NOT NULL,
    total_runs INTEGER DEFAULT 0,
    total_wickets INTEGER DEFAULT 0,
    total_overs NUMERIC(4,1) DEFAULT 0,
    extras INTEGER DEFAULT 0,
    declared BOOLEAN DEFAULT FALSE,
    target INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (batting_team_id) REFERENCES teams(team_id),
    FOREIGN KEY (bowling_team_id) REFERENCES teams(team_id),
    UNIQUE(match_id, innings_number)
);

-- =====================================================
-- INDEXES FOR PERFORMANCE
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_player_id ON players(player_ID);
CREATE INDEX IF NOT EXISTS idx_team_id ON teams(team_id);
CREATE INDEX IF NOT EXISTS idx_match_id ON matches(Match_ID);
CREATE INDEX IF NOT EXISTS idx_innings_match_player ON innings(Match_ID, Player_ID);
CREATE INDEX IF NOT EXISTS idx_results_match ON results(Match_ID);
CREATE INDEX IF NOT EXISTS idx_deliveries_match ON deliveries(match_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_player ON deliveries(striker_id, bowler_id);
CREATE INDEX IF NOT EXISTS idx_match_innings_match ON match_innings(match_id);

-- =====================================================
-- INSERT DEFAULT DATA
-- =====================================================

-- Insert default data sources
INSERT INTO data_sources (source_name, source_url) VALUES
('cricsheet', 'https://cricsheet.org'),
('wikipedia', 'https://wikipedia.org'),
('manual', NULL)
ON CONFLICT (source_name) DO NOTHING;

-- Insert standard formats
INSERT INTO match_formats (format_name, max_overs, max_innings) VALUES
('Test', NULL, 4),
('ODI', 50, 2),
('T20I', 20, 2),
('T20', 20, 2),
('The Hundred', NULL, 2)
ON CONFLICT (format_name) DO NOTHING;

-- Upgrade narrow fields only on databases initialized by the old importer.
DO $$
BEGIN
 IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema=current_schema()
            AND table_name='teams' AND column_name='team_name' AND character_maximum_length=20) THEN
    DROP VIEW IF EXISTS data_validation, team_performance, match_details, player_match_performance, player_stats;
    ALTER TABLE teams ALTER COLUMN team_name TYPE varchar(200);
    ALTER TABLE matches ALTER COLUMN venue TYPE varchar(250);
    ALTER TABLE innings ALTER COLUMN overs TYPE numeric(5,1);
    ALTER TABLE batsman ALTER COLUMN average TYPE numeric(8,2), ALTER COLUMN strike_rate TYPE numeric(8,2);
    ALTER TABLE bowler ALTER COLUMN economy TYPE numeric(8,2);
 END IF;
END $$;

ALTER TABLE innings ADD COLUMN IF NOT EXISTS legal_balls integer;
ALTER TABLE innings ADD COLUMN IF NOT EXISTS dismissals integer;
ALTER TABLE innings ADD COLUMN IF NOT EXISTS batted boolean;
ALTER TABLE matches ADD COLUMN IF NOT EXISTS balls_per_over integer DEFAULT 6;
ALTER TABLE deliveries ADD COLUMN IF NOT EXISTS wicket_details jsonb;
ALTER TABLE deliveries ADD COLUMN IF NOT EXISTS extra_details jsonb;
CREATE UNIQUE INDEX IF NOT EXISTS matches_cricsheet ON matches(cricsheet_id);
CREATE INDEX IF NOT EXISTS players_registry ON players(cricsheet_id);
CREATE INDEX IF NOT EXISTS players_name ON players(name);
CREATE INDEX IF NOT EXISTS teams_name ON teams(team_name);

-- VIEWS FOR BACKWARD COMPATIBILITY
-- =====================================================

-- Player statistics view
CREATE OR REPLACE VIEW player_stats AS
WITH scores AS (
    SELECT striker_id AS player_id, match_id, innings_number, sum(runs_scored) AS runs
    FROM deliveries GROUP BY striker_id, match_id, innings_number
), milestones AS (
    SELECT player_id, count(*) FILTER (WHERE runs >= 100) AS hundreds,
        count(*) FILTER (WHERE runs BETWEEN 50 AND 99) AS fifties
    FROM scores GROUP BY player_id
), spells AS (
    SELECT bowler_id AS player_id, match_id, innings_number,
        count(*) FILTER (WHERE wicket_type IN ('bowled','caught','caught and bowled','lbw','stumped','hit wicket')) AS wickets
    FROM deliveries GROUP BY bowler_id, match_id, innings_number
), hauls AS (
    SELECT player_id, count(*) FILTER (WHERE wickets >= 5) AS fifers FROM spells GROUP BY player_id
), totals AS (
    SELECT player_id, sum(runs) AS runs, sum(fours) AS fours, sum(sixes) AS sixes,
        sum(balls_faced) AS balls, sum(dismissals) AS outs, sum(wickets) AS wickets,
        sum(runs_conceded) AS conceded, sum(legal_balls::numeric / balls_per_over) AS overs
    FROM innings JOIN matches USING(match_id) WHERE legal_balls IS NOT NULL GROUP BY player_id
)
SELECT p.player_id, p.name, p.country, p.role,
    COALESCE(t.runs,bat.runs,0)::integer AS total_runs,
    COALESCE(t.fours,bat.fours,0)::integer AS fours,
    COALESCE(t.sixes,bat.sixes,0)::integer AS sixes,
    COALESCE(m.hundreds,bat.centuries,0)::integer AS centuries,
    COALESCE(m.fifties,bat.half_centuries,0)::integer AS half_centuries,
    COALESCE(round(t.runs::numeric/nullif(t.outs,0),2),bat.average) AS batting_average,
    COALESCE(round(100.0*t.runs/nullif(t.balls,0),2),bat.strike_rate) AS strike_rate,
    COALESCE(t.wickets,bowl.wickets,0)::integer AS total_wickets,
    COALESCE(h.fifers,bowl.fifers,0)::integer AS five_wicket_hauls,
    COALESCE(round(t.conceded/nullif(t.overs,0),2),bowl.economy) AS economy_rate,
    COALESCE(bowl.best,'N/A') AS best_bowling,
    COALESCE(bat.motm,0)+COALESCE(bowl.motm,0) AS man_of_the_match
FROM players p
LEFT JOIN totals t USING(player_id)
LEFT JOIN milestones m USING(player_id)
LEFT JOIN hauls h USING(player_id)
LEFT JOIN batsman bat USING(player_id)
LEFT JOIN bowler bowl USING(player_id);

-- Match details view
CREATE OR REPLACE VIEW match_details AS
SELECT 
    m.Match_ID,
    m.Match_Date,
    t1.team_name AS Team1_Name,
    t2.team_name AS Team2_Name,
    m.Venue,
    r.Result_Type,
    t3.team_name AS Winning_Team
FROM 
    matches m
JOIN 
    teams t1 ON m.Team1 = t1.team_id
JOIN 
    teams t2 ON m.Team2 = t2.team_id
LEFT JOIN 
    results r ON m.Match_ID = r.Match_ID
LEFT JOIN 
    teams t3 ON r.Winning_Team = t3.team_id;

-- Player match performance view
CREATE OR REPLACE VIEW player_match_performance AS
SELECT 
    i.Match_ID,
    m.Match_Date,
    p.player_ID AS Player_ID,
    p.Name AS Player_Name,
    p.Role,
    t1.team_name AS Team1,
    t2.team_name AS Team2,
    i.Runs,
    i.Balls_Faced,
    i.Fours,
    i.Sixes,
    CASE WHEN i.Balls_Faced > 0 THEN ROUND((i.Runs::numeric / i.Balls_Faced) * 100, 2) ELSE 0 END AS Strike_Rate,
    i.wickets,
    i.runs_conceded,
    i.overs,
    i.maidens,
    ROUND(i.runs_conceded::numeric * m.balls_per_over / NULLIF(COALESCE(i.legal_balls, trunc(i.overs)*m.balls_per_over + mod(i.overs,1)*10),0),2) AS Economy
FROM 
    innings i
JOIN 
    players p ON i.Player_ID = p.player_ID
JOIN 
    matches m ON i.Match_ID = m.Match_ID
JOIN 
    teams t1 ON m.Team1 = t1.team_id
JOIN 
    teams t2 ON m.Team2 = t2.team_id;

-- Team performance view
CREATE OR REPLACE VIEW team_performance AS
SELECT 
    t.team_id,
    t.team_name,
    p.Name AS Captain,
    c.coach_name AS Coach,
    t.win_rate,
    COUNT(DISTINCT m.Match_ID) AS Total_Matches,
    COUNT(DISTINCT CASE WHEN r.Winning_Team = t.team_id THEN m.Match_ID END) AS Matches_Won,
    ROUND((COUNT(DISTINCT CASE WHEN r.Winning_Team = t.team_id THEN m.Match_ID END)::numeric / 
           NULLIF(COUNT(DISTINCT m.Match_ID), 0)) * 100, 2) AS Win_Percentage
FROM 
    teams t
LEFT JOIN 
    players p ON t.team_captain = p.player_ID
LEFT JOIN 
    coaches c ON t.team_coach = c.coach_id
LEFT JOIN 
    matches m ON t.team_id = m.Team1 OR t.team_id = m.Team2
LEFT JOIN 
    results r ON m.Match_ID = r.Match_ID
GROUP BY 
    t.team_id, t.team_name, p.Name, c.coach_name, t.win_rate;

-- =====================================================
-- HELPER FUNCTIONS (SIMPLIFIED)
-- =====================================================

-- Note: Complex functions removed for compatibility
-- Using simple approach in Python code instead

-- Note: Trigger removed for compatibility - using Python-based stats updates

-- =====================================================
-- VALIDATION VIEW
-- =====================================================

CREATE OR REPLACE VIEW data_validation AS
SELECT 
    'players' as table_name,
    COUNT(*) as total_records,
    COUNT(CASE WHEN name IS NULL OR name = '' THEN 1 END) as missing_names,
    COUNT(CASE WHEN country IS NULL OR country = '' THEN 1 END) as missing_countries
FROM players
UNION ALL
SELECT 
    'teams' as table_name,
    COUNT(*) as total_records,
    COUNT(CASE WHEN team_name IS NULL OR team_name = '' THEN 1 END) as missing_names,
    0 as missing_countries
FROM teams
UNION ALL
SELECT 
    'matches' as table_name,
    COUNT(*) as total_records,
    COUNT(CASE WHEN match_date IS NULL THEN 1 END) as missing_dates,
    COUNT(CASE WHEN venue IS NULL OR venue = '' THEN 1 END) as missing_venues
FROM matches;

-- Schema setup completed successfully
SELECT 'Cricket Analytics schema setup completed successfully!' as status;