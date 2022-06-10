"""
ETL Pipeline for converting EMR data to DHIS2 indicators via FHIR mapping
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import asyncio
import json

from models import EMRPatient, DHIS2DataValue, FHIRMapping
from database import DatabaseManager
from fhir_mapper import FHIRMapper
from dhis2_client import DHIS2Client

logger = logging.getLogger(__name__)

class ETLPipeline:
    def __init__(self, db_manager: DatabaseManager, fhir_mapper: FHIRMapper, dhis2_client: DHIS2Client):
        self.db_manager = db_manager
        self.fhir_mapper = fhir_mapper
        self.dhis2_client = dhis2_client
        self.status = "idle"
        self.last_run = None
        self.records_processed = 0
        self.errors = []

    async def run_etl(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None, force_run: bool = False):
        """Run the ETL pipeline"""
        try:
            self.status = "running"
            logger.info("Starting ETL pipeline")
            
            # Set default date range if not provided
            if not end_date:
                end_date = datetime.now()
            if not start_date:
                start_date = end_date - timedelta(days=1)
            
            # Extract data from EMR
            logger.info(f"Extracting EMR data from {start_date} to {end_date}")
            emr_patients = await self._extract_emr_data(start_date, end_date)
            logger.info(f"Extracted {len(emr_patients)} patient records")
            
            # Transform data using FHIR mapping
            logger.info("Transforming data using FHIR mapping")
            fhir_resources = await self._transform_to_fhir(emr_patients)
            logger.info(f"Generated {len(fhir_resources)} FHIR resources")
            
            # Map FHIR resources to DHIS2 indicators
            logger.info("Mapping FHIR resources to DHIS2 indicators")
            dhis2_values = await self._map_to_dhis2_indicators(fhir_resources)
            logger.info(f"Generated {len(dhis2_values)} DHIS2 data values")
            
            # Load data to DHIS2
            logger.info("Loading data to DHIS2")
            await self._load_to_dhis2(dhis2_values)
            
            # Update status
            self.status = "completed"
            self.last_run = datetime.now()
            self.records_processed = len(emr_patients)
            self.errors = []
            
            logger.info(f"ETL pipeline completed successfully. Processed {len(emr_patients)} records")
            
        except Exception as e:
            self.status = "error"
            self.errors.append(str(e))
            logger.error(f"ETL pipeline failed: {e}")
            raise

    async def _extract_emr_data(self, start_date: datetime, end_date: datetime) -> List[EMRPatient]:
        """Extract patient data from EMR system"""
        try:
            # Query EMR database for patient encounters within date range
            query = """
            SELECT 
                p.patient_id,
                p.given_name,
                p.family_name,
                p.gender,
                p.birthdate,
                e.encounter_id,
                e.encounter_datetime,
                e.encounter_type,
                o.concept_id,
                o.value_text,
                o.value_numeric,
                o.value_datetime
            FROM patient p
            JOIN encounter e ON p.patient_id = e.patient_id
            LEFT JOIN obs o ON e.encounter_id = o.encounter_id
            WHERE e.encounter_datetime BETWEEN %s AND %s
            AND e.voided = 0
            ORDER BY e.encounter_datetime
            """
            
            results = await self.db_manager.execute_query(query, (start_date, end_date))
            
            # Group results by patient and encounter
            patients = {}
            for row in results:
                patient_id = row['patient_id']
                if patient_id not in patients:
                    patients[patient_id] = EMRPatient(
                        patient_id=patient_id,
                        given_name=row['given_name'],
                        family_name=row['family_name'],
                        gender=row['gender'],
                        birthdate=row['birthdate'],
                        encounters=[]
                    )
                
                # Add encounter if not already added
                encounter_id = row['encounter_id']
                if not any(e.encounter_id == encounter_id for e in patients[patient_id].encounters):
                    from models import EMREncounter, EMRObservation
                    encounter = EMREncounter(
                        encounter_id=encounter_id,
                        encounter_datetime=row['encounter_datetime'],
                        encounter_type=row['encounter_type'],
                        observations=[]
                    )
                    patients[patient_id].encounters.append(encounter)
                
                # Add observation
                if row['concept_id']:
                    observation = EMRObservation(
                        concept_id=row['concept_id'],
                        value_text=row['value_text'],
                        value_numeric=row['value_numeric'],
                        value_datetime=row['value_datetime']
                    )
                    # Find the encounter and add observation
                    for encounter in patients[patient_id].encounters:
                        if encounter.encounter_id == encounter_id:
                            encounter.observations.append(observation)
                            break
            
            return list(patients.values())
            
        except Exception as e:
            logger.error(f"Error extracting EMR data: {e}")
            raise

    async def _transform_to_fhir(self, emr_patients: List[EMRPatient]) -> List[Dict]:
        """Transform EMR data to FHIR resources"""
        try:
            fhir_resources = []
            
            for patient in emr_patients:
                # Create Patient resource
                patient_resource = await self.fhir_mapper.map_patient_to_fhir(patient)
                fhir_resources.append(patient_resource)
                
                # Create Encounter resources
                for encounter in patient.encounters:
                    encounter_resource = await self.fhir_mapper.map_encounter_to_fhir(encounter, patient)
                    fhir_resources.append(encounter_resource)
                    
                    # Create Observation resources
                    for observation in encounter.observations:
                        observation_resource = await self.fhir_mapper.map_observation_to_fhir(observation, encounter, patient)
                        fhir_resources.append(observation_resource)
            
            return fhir_resources
            
        except Exception as e:
            logger.error(f"Error transforming to FHIR: {e}")
            raise

    async def _map_to_dhis2_indicators(self, fhir_resources: List[Dict]) -> List[DHIS2DataValue]:
        """Map FHIR resources to DHIS2 indicators"""
        try:
            dhis2_values = []
            
            for resource in fhir_resources:
                if resource['resourceType'] == 'Patient':
                    # Map patient demographics to DHIS2
                    patient_values = await self.fhir_mapper.map_patient_to_dhis2(resource)
                    dhis2_values.extend(patient_values)
                
                elif resource['resourceType'] == 'Encounter':
                    # Map encounter data to DHIS2
                    encounter_values = await self.fhir_mapper.map_encounter_to_dhis2(resource)
                    dhis2_values.extend(encounter_values)
                
                elif resource['resourceType'] == 'Observation':
                    # Map observation data to DHIS2 indicators
                    observation_values = await self.fhir_mapper.map_observation_to_dhis2(resource)
                    dhis2_values.extend(observation_values)
            
            return dhis2_values
            
        except Exception as e:
            logger.error(f"Error mapping to DHIS2 indicators: {e}")
            raise

    async def _load_to_dhis2(self, dhis2_values: List[DHIS2DataValue]):
        """Load data values to DHIS2"""
        try:
            # Group values by data set and period
            grouped_values = {}
            for value in dhis2_values:
                key = f"{value.data_set_id}_{value.period}"
                if key not in grouped_values:
                    grouped_values[key] = []
                grouped_values[key].append(value)
            
            # Send each group to DHIS2
            for key, values in grouped_values.items():
                await self.dhis2_client.send_data_values(values)
                logger.info(f"Sent {len(values)} data values to DHIS2 for {key}")
            
        except Exception as e:
            logger.error(f"Error loading to DHIS2: {e}")
            raise

    async def get_status(self) -> Dict[str, Any]:
        """Get current ETL pipeline status"""
        return {
            "status": self.status,
            "last_run": self.last_run,
            "records_processed": self.records_processed,
            "errors": self.errors
        }