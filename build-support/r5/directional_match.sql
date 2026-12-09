-- Additive directional evidence; never promote to formal tariff mapping.
CREATE TABLE directional_osm_match AS
SELECT p.region,p.version,p.feature,p.segment,p.forward,p.way,p.orientation,c.highway,c.motorroad
FROM provisional p JOIN motorroad_candidate c ON c.way=p.way
JOIN motorroad_direction m ON m.way=p.way AND m.forward=p.orientation;
CREATE UNIQUE INDEX directional_osm_match_key ON directional_osm_match(region,version,feature,segment,forward);
CREATE VIEW motorroad_unrepresented AS
SELECT c.way,c.highway,c.name,c.ref,m.forward
FROM motorroad_candidate c LEFT JOIN motorroad_direction m ON m.way=c.way
WHERE NOT EXISTS(SELECT 1 FROM directional_osm_match x WHERE x.way=c.way AND x.orientation=m.forward);
