-- Table: area_alias. Holds: each raw spelling of an area and its standard name.
-- Grain: one row per raw spelling.
-- 'Kakkanad East' mapped to KAKKANAD is an assumption, to confirm.
CREATE OR REPLACE TABLE area_alias AS
SELECT * FROM (VALUES
 ('ALWAYE','ALUVA'),('Aluva','ALUVA'),
 ('EDAPALLY','EDAPPALLY'),('Edappally','EDAPPALLY'),
 ('KKD','KAKKANAD'),('Kakkanad','KAKKANAD'),('Kakkanad East','KAKKANAD')
) AS t(raw_area, standard_area);
