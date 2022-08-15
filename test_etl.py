"""
Tests for EMR to DHIS2 ETL pipeline
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch

from models import EMRPatient, EMREncounter, EMRObservation, DHIS2DataValue, Gender
from etl_pipeline import ETLPipeline
from fhir_mapper import FHIRMapper
from dhis2_client import DHIS2Client
from database import DatabaseManager

class TestETLPipeline:
    """Test cases for ETL pipeline"""
    
    @pytest.fixture
    def sample_patient(self):
        """Create a sample patient for testing"""
        return EMRPatient(
            patient_id=1,
            given_name="John",
            family_name="Doe",
            gender=Gender.MALE,
            birthdate=datetime(1985, 3, 15),
            encounters=[
                EMREncounter(
                    encounter_id=1,
                    encounter_datetime=datetime(2024, 1, 15, 9, 30),
                    encounter_type="1",
                    observations=[
                        EMRObservation(
                            concept_id=5089,
                            value_numeric=175.5
                        ),
                        EMRObservation(
                            concept_id=5085,
                            value_numeric=70.2
                        )
                    ]
                )
            ]
        )
    
    @pytest.fixture
    def mock_db_manager(self):
        """Create a mock database manager"""
        db_manager = Mock(spec=DatabaseManager)
        db_manager.execute_query = AsyncMock(return_value=[])
        return db_manager
    
    @pytest.fixture
    def mock_fhir_mapper(self):
        """Create a mock FHIR mapper"""
        fhir_mapper = Mock(spec=FHIRMapper)
        fhir_mapper.map_patient_to_fhir = AsyncMock(return_value={
            "resourceType": "Patient",
            "id": "1",
            "gender": "male"
        })
        fhir_mapper.map_encounter_to_fhir = AsyncMock(return_value={
            "resourceType": "Encounter",
            "id": "1",
            "status": "finished"
        })
        fhir_mapper.map_observation_to_fhir = AsyncMock(return_value={
            "resourceType": "Observation",
            "id": "1_5089",
            "status": "final"
        })
        fhir_mapper.map_patient_to_dhis2 = AsyncMock(return_value=[
            DHIS2DataValue(
                data_element_id="GENDER_INDICATOR",
                org_unit_id="DEFAULT_ORG_UNIT",
                period="20240115",
                value=1,
                data_set_id="DEMOGRAPHICS"
            )
        ])
        fhir_mapper.map_encounter_to_dhis2 = AsyncMock(return_value=[
            DHIS2DataValue(
                data_element_id="OUTPATIENT_ENCOUNTERS",
                org_unit_id="DEFAULT_ORG_UNIT",
                period="20240115",
                value=1,
                data_set_id="ENCOUNTERS"
            )
        ])
        fhir_mapper.map_observation_to_dhis2 = AsyncMock(return_value=[
            DHIS2DataValue(
                data_element_id="HEIGHT_CM",
                org_unit_id="DEFAULT_ORG_UNIT",
                period="20240115",
                value=175.5,
                data_set_id="VITAL_SIGNS"
            )
        ])
        return fhir_mapper
    
    @pytest.fixture
    def mock_dhis2_client(self):
        """Create a mock DHIS2 client"""
        dhis2_client = Mock(spec=DHIS2Client)
        dhis2_client.send_data_values = AsyncMock(return_value=True)
        return dhis2_client
    
    @pytest.fixture
    def etl_pipeline(self, mock_db_manager, mock_fhir_mapper, mock_dhis2_client):
        """Create ETL pipeline with mocked dependencies"""
        return ETLPipeline(mock_db_manager, mock_fhir_mapper, mock_dhis2_client)
    
    @pytest.mark.asyncio
    async def test_extract_emr_data(self, etl_pipeline, mock_db_manager):
        """Test EMR data extraction"""
        # Mock database response
        mock_db_manager.execute_query.return_value = [
            {
                'patient_id': 1,
                'given_name': 'John',
                'family_name': 'Doe',
                'gender': 'M',
                'birthdate': datetime(1985, 3, 15),
                'encounter_id': 1,
                'encounter_datetime': datetime(2024, 1, 15, 9, 30),
                'encounter_type': '1',
                'concept_id': 5089,
                'value_numeric': 175.5,
                'value_text': None,
                'value_datetime': None
            }
        ]
        
        start_date = datetime(2024, 1, 15)
        end_date = datetime(2024, 1, 16)
        
        patients = await etl_pipeline._extract_emr_data(start_date, end_date)
        
        assert len(patients) == 1
        assert patients[0].patient_id == 1
        assert patients[0].given_name == "John"
        assert len(patients[0].encounters) == 1
        assert len(patients[0].encounters[0].observations) == 1
    
    @pytest.mark.asyncio
    async def test_transform_to_fhir(self, etl_pipeline, sample_patient, mock_fhir_mapper):
        """Test FHIR transformation"""
        fhir_resources = await etl_pipeline._transform_to_fhir([sample_patient])
        
        assert len(fhir_resources) == 3  # Patient + Encounter + 2 Observations
        assert any(r['resourceType'] == 'Patient' for r in fhir_resources)
        assert any(r['resourceType'] == 'Encounter' for r in fhir_resources)
        assert any(r['resourceType'] == 'Observation' for r in fhir_resources)
    
    @pytest.mark.asyncio
    async def test_map_to_dhis2_indicators(self, etl_pipeline, mock_fhir_mapper):
        """Test DHIS2 indicator mapping"""
        fhir_resources = [
            {"resourceType": "Patient", "id": "1", "gender": "male"},
            {"resourceType": "Encounter", "id": "1", "status": "finished"},
            {"resourceType": "Observation", "id": "1_5089", "status": "final"}
        ]
        
        dhis2_values = await etl_pipeline._map_to_dhis2_indicators(fhir_resources)
        
        assert len(dhis2_values) == 3  # One value per resource
        assert all(isinstance(v, DHIS2DataValue) for v in dhis2_values)
    
    @pytest.mark.asyncio
    async def test_load_to_dhis2(self, etl_pipeline, mock_dhis2_client):
        """Test loading data to DHIS2"""
        dhis2_values = [
            DHIS2DataValue(
                data_element_id="TEST_ELEMENT",
                org_unit_id="TEST_ORG",
                period="20240115",
                value=1,
                data_set_id="TEST_DATASET"
            )
        ]
        
        await etl_pipeline._load_to_dhis2(dhis2_values)
        
        mock_dhis2_client.send_data_values.assert_called_once_with(dhis2_values)
    
    @pytest.mark.asyncio
    async def test_full_etl_pipeline(self, etl_pipeline, mock_db_manager, mock_fhir_mapper, mock_dhis2_client):
        """Test complete ETL pipeline"""
        # Mock database response
        mock_db_manager.execute_query.return_value = [
            {
                'patient_id': 1,
                'given_name': 'John',
                'family_name': 'Doe',
                'gender': 'M',
                'birthdate': datetime(1985, 3, 15),
                'encounter_id': 1,
                'encounter_datetime': datetime(2024, 1, 15, 9, 30),
                'encounter_type': '1',
                'concept_id': 5089,
                'value_numeric': 175.5,
                'value_text': None,
                'value_datetime': None
            }
        ]
        
        start_date = datetime(2024, 1, 15)
        end_date = datetime(2024, 1, 16)
        
        await etl_pipeline.run_etl(start_date, end_date)
        
        # Verify status
        assert etl_pipeline.status == "completed"
        assert etl_pipeline.records_processed == 1
        assert etl_pipeline.last_run is not None
    
    @pytest.mark.asyncio
    async def test_etl_error_handling(self, etl_pipeline, mock_db_manager):
        """Test ETL error handling"""
        # Mock database error
        mock_db_manager.execute_query.side_effect = Exception("Database connection failed")
        
        start_date = datetime(2024, 1, 15)
        end_date = datetime(2024, 1, 16)
        
        with pytest.raises(Exception):
            await etl_pipeline.run_etl(start_date, end_date)
        
        assert etl_pipeline.status == "error"
        assert len(etl_pipeline.errors) > 0

class TestFHIRMapper:
    """Test cases for FHIR mapper"""
    
    @pytest.fixture
    def fhir_mapper(self):
        """Create FHIR mapper instance"""
        return FHIRMapper()
    
    @pytest.fixture
    def sample_patient(self):
        """Create sample patient"""
        return EMRPatient(
            patient_id=1,
            given_name="John",
            family_name="Doe",
            gender=Gender.MALE,
            birthdate=datetime(1985, 3, 15)
        )
    
    @pytest.mark.asyncio
    async def test_map_patient_to_fhir(self, fhir_mapper, sample_patient):
        """Test patient to FHIR mapping"""
        fhir_patient = await fhir_mapper.map_patient_to_fhir(sample_patient)
        
        assert fhir_patient['id'] == '1'
        assert fhir_patient['gender'] == 'male'
        assert fhir_patient['name'][0]['given'][0] == 'John'
        assert fhir_patient['name'][0]['family'] == 'Doe'
    
    @pytest.mark.asyncio
    async def test_map_patient_to_dhis2(self, fhir_mapper):
        """Test patient to DHIS2 mapping"""
        fhir_patient = {
            'id': '1',
            'gender': 'male',
            'birthDate': '1985-03-15'
        }
        
        dhis2_values = await fhir_mapper.map_patient_to_dhis2(fhir_patient)
        
        assert len(dhis2_values) >= 1
        assert any(v.data_element_id == "GENDER_INDICATOR" for v in dhis2_values)

class TestDHIS2Client:
    """Test cases for DHIS2 client"""
    
    @pytest.fixture
    def dhis2_client(self):
        """Create DHIS2 client instance"""
        return DHIS2Client()
    
    @pytest.fixture
    def sample_data_values(self):
        """Create sample data values"""
        return [
            DHIS2DataValue(
                data_element_id="TEST_ELEMENT",
                org_unit_id="TEST_ORG",
                period="20240115",
                value=1,
                data_set_id="TEST_DATASET"
            )
        ]
    
    @pytest.mark.asyncio
    async def test_validate_data_values(self, dhis2_client, sample_data_values):
        """Test data value validation"""
        validation_result = await dhis2_client.validate_data_values(sample_data_values)
        
        assert validation_result['valid'] == True
        assert len(validation_result['errors']) == 0
    
    @pytest.mark.asyncio
    async def test_validate_invalid_data_values(self, dhis2_client):
        """Test validation of invalid data values"""
        invalid_values = [
            DHIS2DataValue(
                data_element_id="",  # Invalid: empty data element
                org_unit_id="TEST_ORG",
                period="20240115",
                value=1,
                data_set_id="TEST_DATASET"
            )
        ]
        
        validation_result = await dhis2_client.validate_data_values(invalid_values)
        
        assert validation_result['valid'] == False
        assert len(validation_result['errors']) > 0

if __name__ == "__main__":
    pytest.main([__file__])