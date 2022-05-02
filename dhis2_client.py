"""
DHIS2 client for sending data values
"""

import logging
import os
import requests
from typing import List, Dict, Any
import json
from datetime import datetime

from models import DHIS2DataValue

logger = logging.getLogger(__name__)

class DHIS2Client:
    def __init__(self):
        self.base_url = os.getenv('DHIS2_URL', 'http://dhis2:8080')
        self.username = os.getenv('DHIS2_USERNAME', 'admin')
        self.password = os.getenv('DHIS2_PASSWORD', 'district')
        self.session = requests.Session()
        self.auth_token = None

    async def authenticate(self):
        """Authenticate with DHIS2"""
        try:
            auth_url = f"{self.base_url}/api/me"
            response = self.session.get(
                auth_url,
                auth=(self.username, self.password),
                timeout=30
            )
            
            if response.status_code == 200:
                self.auth_token = response.headers.get('Set-Cookie')
                logger.info("Successfully authenticated with DHIS2")
                return True
            else:
                logger.error(f"Authentication failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error authenticating with DHIS2: {e}")
            return False

    async def send_data_values(self, data_values: List[DHIS2DataValue]):
        """Send data values to DHIS2"""
        try:
            if not self.auth_token:
                await self.authenticate()
            
            # Convert data values to DHIS2 format
            dhis2_payload = {
                "dataValues": []
            }
            
            for value in data_values:
                dhis2_value = {
                    "dataElement": value.data_element_id,
                    "orgUnit": value.org_unit_id,
                    "period": value.period,
                    "value": str(value.value)
                }
                
                if value.category_option_combo_id:
                    dhis2_value["categoryOptionCombo"] = value.category_option_combo_id
                
                if value.attribute_option_combo_id:
                    dhis2_value["attributeOptionCombo"] = value.attribute_option_combo_id
                
                if value.comment:
                    dhis2_value["comment"] = value.comment
                
                dhis2_payload["dataValues"].append(dhis2_value)
            
            # Send to DHIS2
            url = f"{self.base_url}/api/dataValueSets"
            headers = {
                'Content-Type': 'application/json',
                'Cookie': self.auth_token
            }
            
            response = self.session.post(
                url,
                json=dhis2_payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Successfully sent {len(data_values)} data values to DHIS2")
                return True
            else:
                logger.error(f"Error sending data values: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending data values to DHIS2: {e}")
            return False

    async def get_data_elements(self) -> List[Dict[str, Any]]:
        """Get available data elements from DHIS2"""
        try:
            if not self.auth_token:
                await self.authenticate()
            
            url = f"{self.base_url}/api/dataElements"
            headers = {'Cookie': self.auth_token}
            
            response = self.session.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('dataElements', [])
            else:
                logger.error(f"Error getting data elements: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting data elements: {e}")
            return []

    async def get_org_units(self) -> List[Dict[str, Any]]:
        """Get available organization units from DHIS2"""
        try:
            if not self.auth_token:
                await self.authenticate()
            
            url = f"{self.base_url}/api/organisationUnits"
            headers = {'Cookie': self.auth_token}
            
            response = self.session.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('organisationUnits', [])
            else:
                logger.error(f"Error getting organization units: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting organization units: {e}")
            return []

    async def validate_data_values(self, data_values: List[DHIS2DataValue]) -> Dict[str, Any]:
        """Validate data values before sending"""
        try:
            validation_results = {
                "valid": True,
                "errors": [],
                "warnings": []
            }
            
            # Check for required fields
            for value in data_values:
                if not value.data_element_id:
                    validation_results["errors"].append("Missing data element ID")
                    validation_results["valid"] = False
                
                if not value.org_unit_id:
                    validation_results["errors"].append("Missing organization unit ID")
                    validation_results["valid"] = False
                
                if not value.period:
                    validation_results["errors"].append("Missing period")
                    validation_results["valid"] = False
                
                if value.value is None:
                    validation_results["errors"].append("Missing value")
                    validation_results["valid"] = False
            
            # Check period format (YYYYMMDD)
            for value in data_values:
                if value.period and len(value.period) != 8:
                    validation_results["warnings"].append(f"Period format may be incorrect: {value.period}")
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating data values: {e}")
            return {"valid": False, "errors": [str(e)], "warnings": []}