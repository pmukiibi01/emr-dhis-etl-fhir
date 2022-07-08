-- Initialize OpenMRS database with sample data
-- This is a simplified version for demonstration purposes

-- Create basic tables
CREATE TABLE IF NOT EXISTS patient (
    patient_id INT PRIMARY KEY AUTO_INCREMENT,
    given_name VARCHAR(50),
    family_name VARCHAR(50),
    gender CHAR(1),
    birthdate DATE,
    date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS encounter (
    encounter_id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT,
    encounter_datetime DATETIME,
    encounter_type VARCHAR(50),
    voided BOOLEAN DEFAULT FALSE,
    date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patient(patient_id)
);

CREATE TABLE IF NOT EXISTS obs (
    obs_id INT PRIMARY KEY AUTO_INCREMENT,
    encounter_id INT,
    concept_id INT,
    value_text TEXT,
    value_numeric DECIMAL(10,2),
    value_datetime DATETIME,
    date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (encounter_id) REFERENCES encounter(encounter_id)
);

-- Insert sample patients
INSERT INTO patient (patient_id, given_name, family_name, gender, birthdate) VALUES
(1, 'John', 'Doe', 'M', '1985-03-15'),
(2, 'Jane', 'Smith', 'F', '1990-07-22'),
(3, 'Michael', 'Johnson', 'M', '1978-11-08'),
(4, 'Sarah', 'Williams', 'F', '1992-05-14'),
(5, 'David', 'Brown', 'M', '1988-09-30');

-- Insert sample encounters
INSERT INTO encounter (encounter_id, patient_id, encounter_datetime, encounter_type) VALUES
(1, 1, '2024-01-15 09:30:00', '1'),
(2, 2, '2024-01-15 10:15:00', '1'),
(3, 3, '2024-01-15 11:00:00', '2'),
(4, 4, '2024-01-15 14:30:00', '1'),
(5, 5, '2024-01-15 15:45:00', '3');

-- Insert sample observations
INSERT INTO obs (encounter_id, concept_id, value_numeric) VALUES
-- Patient 1 - Height and Weight
(1, 5089, 175.5),  -- Height in cm
(1, 5085, 70.2),   -- Weight in kg
(1, 5088, 120),    -- Systolic BP
(1, 5087, 80),     -- Diastolic BP
(1, 5086, 36.5),   -- Temperature

-- Patient 2 - Vital signs
(2, 5089, 165.0),  -- Height
(2, 5085, 58.5),   -- Weight
(2, 5088, 110),    -- Systolic BP
(2, 5087, 75),     -- Diastolic BP
(2, 5086, 37.0),   -- Temperature

-- Patient 3 - Emergency visit
(3, 5089, 180.0),  -- Height
(3, 5085, 85.0),   -- Weight
(3, 5088, 140),    -- Systolic BP
(3, 5087, 90),     -- Diastolic BP
(3, 5086, 38.5),   -- Temperature
(3, 5084, 95),     -- Heart Rate
(3, 5083, 22);     -- Respiratory Rate

-- Patient 4 - Routine checkup
(4, 5089, 160.0),  -- Height
(4, 5085, 55.0),   -- Weight
(4, 5088, 105),    -- Systolic BP
(4, 5087, 70),     -- Diastolic BP
(4, 5086, 36.8),   -- Temperature

-- Patient 5 - Inpatient
(5, 5089, 185.0),  -- Height
(5, 5085, 90.0),   -- Weight
(5, 5088, 130),    -- Systolic BP
(5, 5087, 85),     -- Diastolic BP
(5, 5086, 37.2),   -- Temperature
(5, 5084, 88),     -- Heart Rate
(5, 5083, 18);     -- Respiratory Rate