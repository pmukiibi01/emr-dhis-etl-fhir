"""
Database manager for EMR to DHIS2 ETL pipeline
"""

import logging
import os
from typing import List, Dict, Any, Optional
import asyncio
import aiomysql
import psycopg2
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.emr_engine = None
        self.dhis2_engine = None
        self.fhir_engine = None
        
    async def initialize(self):
        """Initialize database connections"""
        try:
            # EMR Database (MySQL/OpenMRS)
            emr_host = os.getenv('EMR_DB_HOST', 'mysql')
            emr_port = int(os.getenv('EMR_DB_PORT', '3306'))
            emr_user = os.getenv('EMR_DB_USER', 'openmrs')
            emr_password = os.getenv('EMR_DB_PASSWORD', 'openmrs')
            emr_database = os.getenv('EMR_DB_NAME', 'openmrs')
            
            self.emr_engine = create_async_engine(
                f"mysql+aiomysql://{emr_user}:{emr_password}@{emr_host}:{emr_port}/{emr_database}",
                echo=False
            )
            
            # DHIS2 Database (PostgreSQL)
            dhis2_host = os.getenv('DHIS2_DB_HOST', 'postgres')
            dhis2_port = int(os.getenv('DHIS2_DB_PORT', '5432'))
            dhis2_user = os.getenv('DHIS2_DB_USER', 'dhis2')
            dhis2_password = os.getenv('DHIS2_DB_PASSWORD', 'dhis2')
            dhis2_database = os.getenv('DHIS2_DB_NAME', 'dhis2')
            
            self.dhis2_engine = create_async_engine(
                f"postgresql+asyncpg://{dhis2_user}:{dhis2_password}@{dhis2_host}:{dhis2_port}/{dhis2_database}",
                echo=False
            )
            
            # FHIR Database (PostgreSQL)
            fhir_host = os.getenv('FHIR_DB_HOST', 'hapi-postgres')
            fhir_port = int(os.getenv('FHIR_DB_PORT', '5432'))
            fhir_user = os.getenv('FHIR_DB_USER', 'hapi')
            fhir_password = os.getenv('FHIR_DB_PASSWORD', 'hapi')
            fhir_database = os.getenv('FHIR_DB_NAME', 'hapi')
            
            self.fhir_engine = create_async_engine(
                f"postgresql+asyncpg://{fhir_user}:{fhir_password}@{fhir_host}:{fhir_port}/{fhir_database}",
                echo=False
            )
            
            logger.info("Database connections initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing database connections: {e}")
            raise

    async def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute a query on the EMR database"""
        try:
            if not self.emr_engine:
                await self.initialize()
            
            async with self.emr_engine.begin() as conn:
                result = await conn.execute(text(query), params or {})
                rows = result.fetchall()
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            raise

    async def execute_dhis2_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute a query on the DHIS2 database"""
        try:
            if not self.dhis2_engine:
                await self.initialize()
            
            async with self.dhis2_engine.begin() as conn:
                result = await conn.execute(text(query), params or {})
                rows = result.fetchall()
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            logger.error(f"Error executing DHIS2 query: {e}")
            raise

    async def execute_fhir_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute a query on the FHIR database"""
        try:
            if not self.fhir_engine:
                await self.initialize()
            
            async with self.fhir_engine.begin() as conn:
                result = await conn.execute(text(query), params or {})
                rows = result.fetchall()
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            logger.error(f"Error executing FHIR query: {e}")
            raise

    async def close(self):
        """Close database connections"""
        try:
            if self.emr_engine:
                await self.emr_engine.dispose()
            if self.dhis2_engine:
                await self.dhis2_engine.dispose()
            if self.fhir_engine:
                await self.fhir_engine.dispose()
            logger.info("Database connections closed")
        except Exception as e:
            logger.error(f"Error closing database connections: {e}")