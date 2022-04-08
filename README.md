# EMR to DHIS2 ETL Pipeline via FHIR Mapping

This project implements an ETL (Extract, Transform, Load) pipeline that converts patient-level EMR events into program indicators for DHIS2 using FHIR (Fast Healthcare Interoperability Resources) mapping.

## Overview

The ETL pipeline extracts data from OpenMRS/EMR systems, transforms it into FHIR resources, and then maps these resources to DHIS2 indicators for health information system integration.

## Features

- **EMR Data Extraction**: Extracts patient encounters and observations from OpenMRS/MySQL
- **FHIR Transformation**: Converts EMR data to standardized FHIR resources
- **DHIS2 Integration**: Maps FHIR resources to DHIS2 indicators and data values
- **Web Interface**: Browser-accessible dashboard for monitoring and control
- **Automated Scheduling**: Daily ETL runs with configurable schedules
- **Audit Trail**: Comprehensive logging and error tracking
- **Data Validation**: Built-in validation for data quality assurance

## Architecture

```
EMR Database (MySQL) → ETL Pipeline → FHIR Resources → DHIS2 API
                    ↓
              Web Dashboard (FastAPI)
```

## Prerequisites

- Docker and Docker Compose
- Python 3.11+
- MySQL 8.0+ (for EMR data)
- PostgreSQL 13+ (for DHIS2 and FHIR)
- DHIS2 2.40+
- HAPI FHIR Server

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd emr-dhis-etl-fhir
```

### 2. Environment Configuration

Create a `.env` file in the project root:

```env
# EMR Database Configuration
EMR_DB_HOST=mysql
EMR_DB_PORT=3306
EMR_DB_NAME=openmrs
EMR_DB_USER=openmrs
EMR_DB_PASSWORD=openmrs

# DHIS2 Configuration
DHIS2_URL=http://dhis2:8080
DHIS2_USERNAME=admin
DHIS2_PASSWORD=district

# FHIR Server Configuration
FHIR_SERVER_URL=http://hapi-fhir:8080
```

### 3. Start Services

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f emr-etl
```

### 4. Access the Application

- **Web Dashboard**: http://localhost:8000
- **DHIS2**: http://localhost:8080
- **HAPI FHIR**: http://localhost:8081
- **MySQL**: localhost:3306
- **PostgreSQL**: localhost:5432

## Usage

### Web Dashboard

1. Open http://localhost:8000 in your browser
2. View system status and ETL pipeline information
3. Run ETL manually or view logs
4. Monitor data processing progress

### API Endpoints

- `GET /` - Main dashboard
- `GET /etl/status` - ETL pipeline status
- `POST /etl/run` - Run ETL pipeline
- `GET /etl/logs` - View recent logs
- `GET /health` - Health check

### Manual ETL Execution

```bash
# Run ETL for specific date range
curl -X POST "http://localhost:8000/etl/run" \
  -H "Content-Type: application/json" \
  -d '{
    "start_date": "2024-01-01T00:00:00",
    "end_date": "2024-01-31T23:59:59",
    "force_run": true
  }'
```

## Data Structure

### EMR Data Format

The pipeline expects the following EMR database structure:

```sql
-- Patients table
CREATE TABLE patient (
    patient_id INT PRIMARY KEY,
    given_name VARCHAR(50),
    family_name VARCHAR(50),
    gender CHAR(1),
    birthdate DATE
);

-- Encounters table
CREATE TABLE encounter (
    encounter_id INT PRIMARY KEY,
    patient_id INT,
    encounter_datetime DATETIME,
    encounter_type VARCHAR(50)
);

-- Observations table
CREATE TABLE obs (
    obs_id INT PRIMARY KEY,
    encounter_id INT,
    concept_id INT,
    value_text TEXT,
    value_numeric DECIMAL(10,2),
    value_datetime DATETIME
);
```

### Sample Data

Download sample data structure:
```bash
# Download sample EMR data
curl -O http://localhost:8000/api/sample-data/emr-structure.sql
```

## FHIR Mapping

### Patient Mapping

- **EMR Patient** → **FHIR Patient Resource**
- Demographics mapping (name, gender, birth date)
- Identifier assignment

### Encounter Mapping

- **EMR Encounter** → **FHIR Encounter Resource**
- Encounter type classification
- Time period mapping
- Patient reference linking

### Observation Mapping

- **EMR Observation** → **FHIR Observation Resource**
- Concept code mapping to LOINC
- Value type handling (text, numeric, datetime)
- Reference linking to encounters and patients

## DHIS2 Integration

### Data Elements

The pipeline maps FHIR resources to DHIS2 data elements:

- **Demographics**: Gender indicators, age groups
- **Encounters**: Outpatient, emergency, inpatient counts
- **Vital Signs**: Height, weight, blood pressure, temperature
- **Clinical Data**: Laboratory results, diagnoses

### Data Sets

- **DEMOGRAPHICS**: Patient demographic indicators
- **ENCOUNTERS**: Healthcare encounter data
- **VITAL_SIGNS**: Clinical vital signs measurements

## Configuration

### FHIR Concept Mappings

Edit `fhir_mapper.py` to customize concept mappings:

```python
self.concept_mappings = {
    '5089': 'http://loinc.org/8302-2',  # Height
    '5085': 'http://loinc.org/29463-7',  # Weight
    '5088': 'http://loinc.org/8480-6',   # Systolic BP
    # Add more mappings as needed
}
```

### DHIS2 Data Elements

Configure DHIS2 data elements in the mapping functions:

```python
observation_mappings = {
    '8302-2': 'HEIGHT_CM',      # Height
    '29463-7': 'WEIGHT_KG',     # Weight
    '8480-6': 'SBP_MMHG',      # Systolic BP
    # Add more mappings as needed
}
```

## Testing

### Run Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest test_etl.py -v

# Run specific test
pytest test_etl.py::TestETLPipeline::test_extract_emr_data -v
```

### Test Coverage

The test suite covers:
- EMR data extraction
- FHIR transformation
- DHIS2 mapping
- Error handling
- Data validation

## Monitoring and Logging

### Log Files

- **Application Logs**: `logs/etl.log`
- **Docker Logs**: `docker-compose logs emr-etl`

### Monitoring

- **Status Dashboard**: Real-time ETL status
- **Error Tracking**: Comprehensive error logging
- **Performance Metrics**: Processing times and record counts

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   ```bash
   # Check database connectivity
   docker-compose exec emr-etl python -c "from database import DatabaseManager; import asyncio; asyncio.run(DatabaseManager().initialize())"
   ```

2. **DHIS2 Authentication Issues**
   ```bash
   # Test DHIS2 connection
   curl -u admin:district http://localhost:8080/api/me
   ```

3. **FHIR Server Issues**
   ```bash
   # Check FHIR server status
   curl http://localhost:8081/fhir/metadata
   ```

### Debug Mode

Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Development

### Project Structure

```
emr-dhis-etl-fhir/
├── app.py                 # FastAPI web application
├── etl_pipeline.py        # Core ETL logic
├── models.py              # Data models
├── database.py            # Database management
├── fhir_mapper.py         # FHIR mapping utilities
├── dhis2_client.py        # DHIS2 API client
├── test_etl.py           # Test suite
├── requirements.txt       # Python dependencies
├── Dockerfile            # Container configuration
├── docker-compose.yml    # Service orchestration
├── sql/
│   └── init.sql         # Database initialization
└── logs/                 # Log files
```

### Adding New Mappings

1. **FHIR Mapping**: Add new concept mappings in `fhir_mapper.py`
2. **DHIS2 Mapping**: Update data element mappings
3. **Testing**: Add test cases for new mappings

## Production Deployment

### Security Considerations

- Use strong passwords for database connections
- Enable HTTPS for web interface
- Implement proper authentication and authorization
- Regular security updates

### Performance Optimization

- Database indexing for large datasets
- Batch processing for bulk operations
- Connection pooling
- Caching strategies

### Backup and Recovery

- Regular database backups
- Log file rotation
- Configuration backup
- Disaster recovery procedures

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review the logs for error details

## Changelog

### Version 1.0.0
- Initial release
- EMR to DHIS2 ETL pipeline
- FHIR mapping support
- Web dashboard
- Automated scheduling
- Comprehensive testing