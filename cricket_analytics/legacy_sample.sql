-- Insert sample data (players)
INSERT INTO players (Player_ID, Name, Country, Role) VALUES
(1, 'Virat Kohli', 'India', 'Batsman'),
(2, 'Rohit Sharma', 'India', 'Batsman'),
(3, 'Jasprit Bumrah', 'India', 'Bowler'),
(4, 'Kane Williamson', 'New Zealand', 'Batsman'),
(5, 'Trent Boult', 'New Zealand', 'Bowler'),
(6, 'Joe Root', 'England', 'Batsman'),
(7, 'James Anderson', 'England', 'Bowler'),
(8, 'Steve Smith', 'Australia', 'Batsman'),
(9, 'Pat Cummins', 'Australia', 'Bowler'),
(10, 'Babar Azam', 'Pakistan', 'Batsman'),
(11, 'Shaheen Afridi', 'Pakistan', 'Bowler'),
(12, 'Quinton de Kock', 'South Africa', 'Wicket-keeper Batsman'),
(13, 'Kagiso Rabada', 'South Africa', 'Bowler'),
(14, 'Shakib Al Hasan', 'Bangladesh', 'All-rounder'),
(15, 'Rashid Khan', 'Afghanistan', 'Bowler')
ON CONFLICT (Player_ID) DO NOTHING;

-- Insert coaches
INSERT INTO coaches (Coach_ID, Coach_Name, Experience, Rating) VALUES
(1, 'Rahul Dravid', 10, 4.8),
(2, 'Gary Stead', 8, 4.5),
(3, 'Brendon McCullum', 5, 4.7),
(4, 'Andrew McDonald', 6, 4.6),
(5, 'Saqlain Mushtaq', 7, 4.4),
(6, 'Mark Boucher', 9, 4.3),
(7, 'Russell Domingo', 12, 4.2)
ON CONFLICT (Coach_ID) DO NOTHING;

-- Insert teams
INSERT INTO teams (Team_ID, Team_Name, Team_Captain, Team_Coach, Win_Rate) VALUES
(1, 'India', 1, 1, 68.50),
(2, 'New Zealand', 4, 2, 62.30),
(3, 'England', 6, 3, 60.80),
(4, 'Australia', 8, 4, 65.40),
(5, 'Pakistan', 10, 5, 58.20),
(6, 'South Africa', 12, 6, 59.70),
(7, 'Bangladesh', 14, 7, 45.30)
ON CONFLICT (Team_ID) DO NOTHING;

-- Insert matches
INSERT INTO matches (Match_ID, Match_Date, Team1, Team2, Venue) VALUES
(1, '2023-06-10', 1, 2, 'Wankhede Stadium, Mumbai'),
(2, '2023-06-15', 3, 4, 'Lords, London'),
(3, '2023-06-20', 5, 6, 'National Stadium, Karachi'),
(4, '2023-06-25', 7, 1, 'Shere Bangla Stadium, Dhaka'),
(5, '2023-07-01', 2, 3, 'Eden Park, Auckland'),
(6, '2023-07-05', 4, 5, 'MCG, Melbourne'),
(7, '2023-07-10', 6, 7, 'Newlands, Cape Town'),
(8, '2023-07-15', 1, 3, 'Eden Gardens, Kolkata'),
(9, '2023-07-20', 2, 4, 'Basin Reserve, Wellington'),
(10, '2023-07-25', 5, 7, 'Gaddafi Stadium, Lahore')
ON CONFLICT (Match_ID) DO NOTHING;

-- Insert results
INSERT INTO results (Match_ID, Winning_Team, Result_Type) VALUES
(1, 1, 'By 45 runs'),
(2, 3, 'By 3 wickets'),
(3, 6, 'By 25 runs'),
(4, 1, 'By 5 wickets'),
(5, 2, 'By 18 runs'),
(6, 4, 'By 6 wickets'),
(7, 6, 'By 72 runs'),
(8, 1, 'By 8 wickets'),
(9, 4, 'By 4 wickets'),
(10, 5, 'By 35 runs')
ON CONFLICT (Match_ID) DO NOTHING;

-- Insert batsman stats
INSERT INTO batsman (Player_ID, Runs, Fours, Sixes, Centuries, Half_Centuries, Double_Centuries, Innings, Average, Best_Score, Strike_Rate, MOTM) VALUES
(1, 12650, 1200, 230, 43, 64, 1, 265, 59.31, 254, 93.25, 35),
(2, 9825, 950, 280, 29, 52, 0, 240, 48.87, 212, 88.90, 28),
(4, 7580, 820, 85, 24, 33, 0, 190, 54.14, 189, 79.50, 22),
(6, 10285, 1100, 45, 28, 55, 1, 230, 50.17, 226, 75.80, 25),
(8, 8765, 890, 95, 27, 36, 0, 185, 61.37, 239, 73.40, 24),
(10, 4325, 410, 65, 17, 19, 0, 95, 56.82, 158, 89.70, 15),
(12, 5680, 580, 190, 16, 28, 0, 150, 44.37, 178, 95.60, 18),
(14, 4120, 390, 110, 9, 25, 0, 120, 38.50, 134, 85.30, 12)
ON CONFLICT (Player_ID) DO NOTHING;

-- Insert bowler stats
INSERT INTO bowler (Player_ID, Wickets, Fifers, Economy, Best, Innings, MOTM) VALUES
(3, 285, 8, 3.85, '6/19', 160, 20),
(5, 310, 10, 4.25, '7/34', 175, 22),
(7, 640, 31, 2.85, '7/42', 290, 35),
(9, 215, 7, 3.65, '6/23', 120, 18),
(11, 195, 6, 4.15, '6/35', 110, 15),
(13, 255, 11, 3.95, '7/29', 145, 19),
(14, 280, 9, 4.35, '6/27', 165, 17),
(15, 170, 5, 4.05, '5/18', 95, 12)
ON CONFLICT (Player_ID) DO NOTHING;

-- Insert sample innings data
INSERT INTO innings (Match_ID, Player_ID, Runs, Balls_Faced, Fours, Sixes, Runs_Conceded, Wickets, Overs, Maidens) VALUES
(1, 1, 120, 140, 12, 3, 0, 0, 0, 0),
(1, 2, 85, 95, 8, 2, 0, 0, 0, 0),
(1, 3, 15, 10, 2, 0, 35, 3, 8.0, 1),
(1, 4, 65, 80, 6, 1, 0, 0, 0, 0),
(1, 5, 10, 15, 1, 0, 48, 2, 9.0, 0),
(2, 6, 95, 120, 10, 0, 0, 0, 0, 0),
(2, 7, 5, 10, 0, 0, 30, 4, 9.0, 2),
(2, 8, 75, 90, 8, 1, 0, 0, 0, 0),
(2, 9, 20, 15, 3, 0, 42, 3, 8.0, 1),
(3, 10, 85, 95, 9, 2, 0, 0, 0, 0),
(3, 11, 10, 8, 1, 0, 38, 2, 7.0, 0),
(3, 12, 110, 115, 12, 3, 0, 0, 0, 0),
(3, 13, 15, 10, 2, 0, 45, 3, 8.0, 1),
(4, 14, 75, 85, 7, 2, 42, 2, 8.0, 0),
(4, 1, 95, 105, 10, 2, 0, 0, 0, 0),
(4, 2, 65, 70, 7, 1, 0, 0, 0, 0),
(4, 3, 10, 8, 1, 0, 30, 3, 7.0, 1),
(5, 4, 88, 100, 9, 1, 0, 0, 0, 0),
(5, 5, 12, 10, 2, 0, 35, 3, 8.0, 1),
(5, 6, 70, 85, 7, 0, 0, 0, 0, 0),
(5, 7, 5, 8, 0, 0, 40, 2, 9.0, 1),
(6, 8, 105, 120, 11, 2, 0, 0, 0, 0),
(6, 9, 15, 12, 2, 0, 32, 4, 8.0, 2),
(6, 10, 75, 90, 8, 1, 0, 0, 0, 0),
(6, 11, 10, 8, 1, 0, 45, 2, 7.0, 0),
(7, 12, 120, 130, 14, 3, 0, 0, 0, 0),
(7, 13, 25, 20, 3, 1, 30, 5, 8.0, 2),
(7, 14, 65, 75, 7, 1, 48, 2, 9.0, 0),
(7, 15, 10, 15, 1, 0, 42, 3, 8.0, 1),
(8, 1, 135, 145, 15, 4, 0, 0, 0, 0),
(8, 2, 95, 100, 10, 3, 0, 0, 0, 0),
(8, 3, 20, 15, 3, 0, 28, 4, 8.0, 2),
(8, 6, 65, 80, 7, 0, 0, 0, 0, 0),
(8, 7, 10, 15, 1, 0, 52, 2, 9.0, 1),
(9, 4, 75, 90, 8, 1, 0, 0, 0, 0),
(9, 5, 15, 12, 2, 0, 45, 2, 8.0, 0),
(9, 8, 95, 110, 10, 2, 0, 0, 0, 0),
(9, 9, 25, 20, 3, 1, 35, 3, 7.0, 1),
(10, 10, 110, 125, 12, 3, 0, 0, 0, 0),
(10, 11, 15, 10, 2, 0, 32, 3, 7.0, 1),
(10, 14, 75, 85, 8, 2, 45, 2, 8.0, 0),
(10, 15, 5, 8, 0, 0, 38, 2, 6.0, 0)
ON CONFLICT (Match_ID, Player_ID) DO NOTHING;

-- =====================================================
