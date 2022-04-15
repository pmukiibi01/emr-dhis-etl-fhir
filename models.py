"""
Data models for EMR to DHIS2 ETL pipeline
"""

from datetime import datetime
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from enum import Enum

class Gender(str, Enum):
    MALE = "M"
    FEMALE = "F"
    OTHER = "O"
    UNKNOWN = "U"

class EMRPatient(BaseModel):
    patient_id: int
    given_name: str
    family_name: str
    gender: Gender
    birthdate: Optional[datetime] = None
    encounters: List['EMREncounter'] = []

class EMREncounter(BaseModel):
    encounter_id: int
    encounter_datetime: datetime
    encounter_type: str
    observations: List['EMRObservation'] = []

class EMRObservation(BaseModel):
    concept_id: int
    value_text: Optional[str] = None
    value_numeric: Optional[float] = None
    value_datetime: Optional[datetime] = None

class DHIS2DataValue(BaseModel):
    data_element_id: str
    org_unit_id: str
    period: str
    value: Any
    data_set_id: str
    category_option_combo_id: Optional[str] = None
    attribute_option_combo_id: Optional[str] = None
    comment: Optional[str] = None

class FHIRMapping(BaseModel):
    source_concept: str
    target_fhir_resource: str
    target_fhir_element: str
    mapping_rule: str
    dhis2_indicator: Optional[str] = None

class ETLStatus(BaseModel):
    status: str
    last_run: Optional[datetime]
    records_processed: int
    errors: List[str] = []

# Update forward references
EMRPatient.model_rebuild()
EMREncounter.model_rebuild()