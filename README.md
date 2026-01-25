# Cricket Analytics Pipeline

A comprehensive cricket analytics system that ingests data from Cricsheet and provides interactive dashboards for cricket statistics analysis.

## Features

- **Data Ingestion**: Automated download and processing of cricket data from Cricsheet
- **Database Schema**: Extended PostgreSQL schema supporting both historical and live data
- **Backward Compatibility**: Maintains compatibility with existing Streamlit dashboards
- **Interactive Dashboard**: Comprehensive Streamlit app for cricket analytics
- **Player & Team Analytics**: Detailed statistics and performance analysis
- **Match Analysis**: Ball-by-ball data processing and match insights

## Quick Start

### Prerequisites

- Python 3.8+
- PostgreSQL database
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd cricket_analytics
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Setup environment variables:
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your database credentials
# DB_HOST=localhost
# DB_DATABASE=postgres
# DB_USER=your_username
# DB_PASSWORD=your_password
# DB_PORT=5432
```

4. Setup database:
```bash
# Create PostgreSQL database
createdb cricket_analytics

# Run schema setup (will be done automatically on first sync)
```

### Usage

#### Data Synchronization

Run the data sync to download and process cricket data:

```bash
# Full sync (downloads and processes all data)
python sync.py

# Limit processing to first 100 matches
python sync.py --limit 100

# Skip download, process existing data only
python sync.py --no-download
```

#### Run Dashboard

Start the Streamlit dashboard:

```bash
streamlit run app.py
```

The dashboard will be available at `http://localhost:8501`

## Project Structure

```
cricket_analytics/
├── .env                   # Database credentials (create from .env.example)
├── .env.example          # Environment variables template
├── schema.sql            # Complete database schema
├── sync.py               # Main data synchronization script
├── app.py                # Streamlit dashboard application
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── src/                 # Source modules
│   ├── db.py            # Database connection and operations
│   ├── downloader.py    # Data download from Cricsheet
│   ├── parser.py        # YAML/CSV data parsing
│   └── mapper.py        # Data mapping to database schema
├── data/                # Downloaded cricket data (auto-created)
└── logs/                # Application logs (auto-created)
```

## Database Schema

The system uses an extended PostgreSQL schema that:

- **Maintains backward compatibility** with existing tables (`players`, `teams`, `matches`, `innings`, etc.)
- **Adds new tables** for enhanced functionality (`deliveries`, `venues`, `match_formats`, etc.)
- **Supports data sources** tracking (Cricsheet, Wikipedia, manual)
- **Includes helper functions** for data integrity and player/team resolution

### Key Tables

- `players` - Player information with extended metadata
- `teams` - Team information with aliases support
- `matches` - Match details with format and venue information
- `innings` - Player performance data (backward compatible)
- `deliveries` - Ball-by-ball data for detailed analysis
- `venues` - Venue information with capacity and location
- `match_formats` - Cricket formats (Test, ODI, T20I, etc.)

## Dashboard Features

### Home Page
- Top batsmen and bowlers overview
- Recent matches summary
- Quick statistics

### Player Statistics
- Detailed batting and bowling statistics
- Performance trends and charts
- Recent match performances

### Team Analysis
- Team overview with captain and coach information
- Player contributions analysis
- Win/loss records and trends

### Match Analysis
- Individual match details
- Player performances in specific matches
- Top performers identification

### Head-to-Head Analysis
- Team vs team historical records
- Match history and results
- Performance comparisons

## Data Sources

- **Cricsheet**: Primary source for match data (YAML format)
- **Wikipedia**: Additional player and team metadata
- **Manual**: Support for manually entered data

## Configuration

### Database Configuration
Create a `.env` file in the project root with your database credentials:
```bash
DB_HOST=localhost
DB_DATABASE=cricket_analytics
DB_USER=your_username
DB_PASSWORD=your_password
DB_PORT=5432
```

**Security Note**: Never commit the `.env` file to version control. Use `.env.example` as a template.

### Data Download
The system automatically downloads data from Cricsheet. You can configure:
- Download formats in `src/downloader.py`
- Rate limiting and request delays
- Data storage locations

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Verify PostgreSQL is running
   - Check database credentials
   - Ensure database exists

2. **Schema Setup Issues**
   - Run `python sync.py` to auto-setup schema
   - Check PostgreSQL permissions
   - Verify SQL syntax compatibility

3. **Data Download Issues**
   - Check internet connection
   - Verify Cricsheet URLs are accessible
   - Check disk space for data storage

4. **Dashboard Not Loading**
   - Verify Streamlit installation: `pip install streamlit`
   - Check port 8501 is available
   - Verify database connection from dashboard

### Logs

Check application logs in the `logs/` directory for detailed error information.

## Development

### Adding New Features

1. **Database Changes**: Update `schema.sql`
2. **Data Processing**: Modify parsers in `src/parser.py`
3. **Dashboard**: Add new pages/features in `app.py`

### Testing

Run basic functionality test:
```bash
python sync.py --limit 5
streamlit run app.py
```

## Performance

- **Batch Processing**: Processes matches in batches for efficiency
- **Caching**: Uses in-memory caching for frequently accessed data
- **Indexing**: Database indexes for optimal query performance
- **Progress Tracking**: Visual progress bars for long-running operations

## License

This project is for educational and analytical purposes. Please respect Cricsheet's terms of use when downloading data.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review application logs
3. Verify database connectivity
4. Ensure all dependencies are installed

---

**Note**: This system is designed to work with existing cricket analytics setups while providing enhanced functionality through extended schema and modern data processing capabilities.
