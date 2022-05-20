"""
FHIR mapping utilities for EMR to DHIS2 ETL pipeline
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from fhir.resources.patient import Patient
from fhir.resources.encounter import Encounter
from fhir.resources.observation import Observation
from fhir.resources.humanname import HumanName
from fhir.resources.identifier import Identifier
from fhir.resources.coding import Coding
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.reference import Reference

from models import EMRPatient, EMREncounter, EMRObservation, DHIS2DataValue

logger = logging.getLogger(__name__)

class FHIRMapper:
    def __init__(self):
        self.concept_mappings = {
            # Common concept mappings
            '5089': 'http://loinc.org/8302-2',  # Height
            '5085': 'http://loinc.org/29463-7',  # Weight
            '5088': 'http://loinc.org/8480-6',   # Systolic BP
            '5087': 'http://loinc.org/8462-4',   # Diastolic BP
            '5086': 'http://loinc.org/8310-5',   # Temperature
            '5084': 'http://loinc.org/8867-4',   # Heart Rate
            '5083': 'http://loinc.org/9279-1',   # Respiratory Rate
        }
        
        self.encounter_type_mappings = {
            '1': 'http://terminology.hl7.org/CodeSystem/v3-ActCode|AMB',  # Outpatient
            '2': 'http://terminology.hl7.org/CodeSystem/v3-ActCode|EMER', # Emergency
            '3': 'http://terminology.hl7.org/CodeSystem/v3-ActCode|IMP', # Inpatient
        }

    async def map_patient_to_fhir(self, patient: EMRPatient) -> Dict[str, Any]:
        """Map EMR patient to FHIR Patient resource"""
        try:
            # Create Patient resource
            fhir_patient = Patient()
            fhir_patient.id = str(patient.patient_id)
            
            # Add identifier
            identifier = Identifier()
            identifier.system = "http://openmrs.org/patient"
            identifier.value = str(patient.patient_id)
            fhir_patient.identifier = [identifier]
            
            # Add name
            name = HumanName()
            name.given = [patient.given_name]
            name.family = patient.family_name
            fhir_patient.name = [name]
            
            # Add gender
            gender_mapping = {
                'M': 'male',
                'F': 'female',
                'O': 'other',
                'U': 'unknown'
            }
            fhir_patient.gender = gender_mapping.get(patient.gender, 'unknown')
            
            # Add birth date
            if patient.birthdate:
                fhir_patient.birthDate = patient.birthdate.date()
            
            return fhir_patient.dict()
            
        except Exception as e:
            logger.error(f"Error mapping patient to FHIR: {e}")
            raise

    async def map_encounter_to_fhir(self, encounter: EMREncounter, patient: EMRPatient) -> Dict[str, Any]:
        """Map EMR encounter to FHIR Encounter resource"""
        try:
            # Create Encounter resource
            fhir_encounter = Encounter()
            fhir_encounter.id = str(encounter.encounter_id)
            
            # Add identifier
            identifier = Identifier()
            identifier.system = "http://openmrs.org/encounter"
            identifier.value = str(encounter.encounter_id)
            fhir_encounter.identifier = [identifier]
            
            # Add status
            fhir_encounter.status = "finished"
            
            # Add class
            class_coding = Coding()
            class_coding.system = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
            class_coding.code = self.encounter_type_mappings.get(encounter.encounter_type, "AMB")
            class_coding.display = encounter.encounter_type
            
            from fhir.resources.coding import Coding
            from fhir.resources.codeableconcept import CodeableConcept
            class_concept = CodeableConcept()
            class_concept.coding = [class_coding]
            fhir_encounter.class_fhir = class_concept
            
            # Add subject reference
            subject_ref = Reference()
            subject_ref.reference = f"Patient/{patient.patient_id}"
            fhir_encounter.subject = subject_ref
            
            # Add period
            from fhir.resources.period import Period
            period = Period()
            period.start = encounter.encounter_datetime
            fhir_encounter.period = period
            
            return fhir_encounter.dict()
            
        except Exception as e:
            logger.error(f"Error mapping encounter to FHIR: {e}")
            raise

    async def map_observation_to_fhir(self, observation: EMRObservation, encounter: EMREncounter, patient: EMRPatient) -> Dict[str, Any]:
        """Map EMR observation to FHIR Observation resource"""
        try:
            # Create Observation resource
            fhir_observation = Observation()
            fhir_observation.id = f"{encounter.encounter_id}_{observation.concept_id}"
            
            # Add identifier
            identifier = Identifier()
            identifier.system = "http://openmrs.org/obs"
            identifier.value = f"{encounter.encounter_id}_{observation.concept_id}"
            fhir_observation.identifier = [identifier]
            
            # Add status
            fhir_observation.status = "final"
            
            # Add code
            code_coding = Coding()
            code_coding.system = "http://openmrs.org/concepts"
            code_coding.code = str(observation.concept_id)
            code_coding.display = f"Concept {observation.concept_id}"
            
            # Map to LOINC if available
            if str(observation.concept_id) in self.concept_mappings:
                loinc_coding = Coding()
                loinc_coding.system = "http://loinc.org"
                loinc_coding.code = self.concept_mappings[str(observation.concept_id)].split('/')[-1]
                code_concept = CodeableConcept()
                code_concept.coding = [code_coding, loinc_coding]
            else:
                code_concept = CodeableConcept()
                code_concept.coding = [code_coding]
            
            fhir_observation.code = code_concept
            
            # Add subject reference
            subject_ref = Reference()
            subject_ref.reference = f"Patient/{patient.patient_id}"
            fhir_observation.subject = subject_ref
            
            # Add encounter reference
            encounter_ref = Reference()
            encounter_ref.reference = f"Encounter/{encounter.encounter_id}"
            fhir_observation.encounter = encounter_ref
            
            # Add value based on observation type
            if observation.value_text:
                fhir_observation.valueString = observation.value_text
            elif observation.value_numeric is not None:
                fhir_observation.valueQuantity = {
                    "value": observation.value_numeric,
                    "unit": "unit",
                    "system": "http://unitsofmeasure.org"
                }
            elif observation.value_datetime:
                fhir_observation.valueDateTime = observation.value_datetime.isoformat()
            
            return fhir_observation.dict()
            
        except Exception as e:
            logger.error(f"Error mapping observation to FHIR: {e}")
            raise

    async def map_patient_to_dhis2(self, fhir_patient: Dict[str, Any]) -> List[DHIS2DataValue]:
        """Map FHIR Patient resource to DHIS2 data values"""
        try:
            values = []
            
            # Map patient demographics to DHIS2 indicators
            patient_id = fhir_patient.get('id')
            gender = fhir_patient.get('gender', 'unknown')
            birth_date = fhir_patient.get('birthDate')
            
            # Gender indicator
            if gender in ['male', 'female']:
                values.append(DHIS2DataValue(
                    data_element_id="GENDER_INDICATOR",
                    org_unit_id="DEFAULT_ORG_UNIT",
                    period=datetime.now().strftime("%Y%m%d"),
                    value=1 if gender == 'male' else 0,
                    data_set_id="DEMOGRAPHICS"
                ))
            
            # Age group indicator (if birth date available)
            if birth_date:
                from datetime import datetime
                birth_dt = datetime.strptime(birth_date, "%Y-%m-%d")
                age = (datetime.now() - birth_dt).days // 365
                
                age_group = "0-4" if age < 5 else "5-14" if age < 15 else "15-49" if age < 50 else "50+"
                values.append(DHIS2DataValue(
                    data_element_id="AGE_GROUP_INDICATOR",
                    org_unit_id="DEFAULT_ORG_UNIT",
                    period=datetime.now().strftime("%Y%m%d"),
                    value=age_group,
                    data_set_id="DEMOGRAPHICS"
                ))
            
            return values
            
        except Exception as e:
            logger.error(f"Error mapping patient to DHIS2: {e}")
            raise

    async def map_encounter_to_dhis2(self, fhir_encounter: Dict[str, Any]) -> List[DHIS2DataValue]:
        """Map FHIR Encounter resource to DHIS2 data values"""
        try:
            values = []
            
            encounter_id = fhir_encounter.get('id')
            encounter_class = fhir_encounter.get('class', {}).get('coding', [])
            
            # Map encounter type
            if encounter_class:
                encounter_code = encounter_class[0].get('code', 'AMB')
                encounter_type_mapping = {
                    'AMB': 'OUTPATIENT',
                    'EMER': 'EMERGENCY',
                    'IMP': 'INPATIENT'
                }
                
                values.append(DHIS2DataValue(
                    data_element_id=f"{encounter_type_mapping.get(encounter_code, 'OUTPATIENT')}_ENCOUNTERS",
                    org_unit_id="DEFAULT_ORG_UNIT",
                    period=datetime.now().strftime("%Y%m%d"),
                    value=1,
                    data_set_id="ENCOUNTERS"
                ))
            
            return values
            
        except Exception as e:
            logger.error(f"Error mapping encounter to DHIS2: {e}")
            raise

    async def map_observation_to_dhis2(self, fhir_observation: Dict[str, Any]) -> List[DHIS2DataValue]:
        """Map FHIR Observation resource to DHIS2 data values"""
        try:
            values = []
            
            observation_code = fhir_observation.get('code', {}).get('coding', [])
            observation_value = fhir_observation.get('valueQuantity', {})
            
            if observation_code and observation_value:
                code = observation_code[0].get('code', '')
                value = observation_value.get('value')
                unit = observation_value.get('unit', '')
                
                # Map specific observations to DHIS2 indicators
                observation_mappings = {
                    '8302-2': 'HEIGHT_CM',      # Height
                    '29463-7': 'WEIGHT_KG',     # Weight
                    '8480-6': 'SBP_MMHG',      # Systolic BP
                    '8462-4': 'DBP_MMHG',      # Diastolic BP
                    '8310-5': 'TEMP_C',        # Temperature
                    '8867-4': 'HEART_RATE',    # Heart Rate
                    '9279-1': 'RESP_RATE',     # Respiratory Rate
                }
                
                if code in observation_mappings:
                    values.append(DHIS2DataValue(
                        data_element_id=observation_mappings[code],
                        org_unit_id="DEFAULT_ORG_UNIT",
                        period=datetime.now().strftime("%Y%m%d"),
                        value=value,
                        data_set_id="VITAL_SIGNS"
                    ))
            
            return values
            
        except Exception as e:
            logger.error(f"Error mapping observation to DHIS2: {e}")
            raise