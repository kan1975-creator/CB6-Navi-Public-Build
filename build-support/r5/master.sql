PRAGMA foreign_keys=ON;
CREATE TABLE source(id TEXT PRIMARY KEY,url TEXT NOT NULL,sha256 TEXT NOT NULL CHECK(length(sha256)=64),effective_date TEXT NOT NULL,locator TEXT NOT NULL);
CREATE TABLE route(id TEXT PRIMARY KEY,name TEXT NOT NULL,operator TEXT NOT NULL,source_id TEXT NOT NULL REFERENCES source(id));
CREATE TABLE node(id TEXT PRIMARY KEY,name TEXT NOT NULL,kind TEXT NOT NULL CHECK(kind IN ('IC','JCT','boundary','terminal','tollgate')),lat REAL NOT NULL,lon REAL NOT NULL,source_id TEXT NOT NULL REFERENCES source(id));
CREATE TABLE section(id TEXT PRIMARY KEY,route_id TEXT NOT NULL REFERENCES route(id),from_node TEXT NOT NULL REFERENCES node(id),to_node TEXT NOT NULL REFERENCES node(id),kind TEXT NOT NULL CHECK(kind IN ('mainline','entry','exit','junction','other')),fare TEXT NOT NULL CHECK(fare IN ('paid','free')),source_id TEXT NOT NULL REFERENCES source(id),CHECK(from_node<>to_node));
CREATE TABLE map_candidate(region TEXT NOT NULL,version INTEGER NOT NULL,feature INTEGER NOT NULL,segment INTEGER NOT NULL,forward INTEGER NOT NULL CHECK(forward IN (0,1)),PRIMARY KEY(region,version,feature,segment,forward));
CREATE TABLE mapping(region TEXT NOT NULL,version INTEGER NOT NULL,feature INTEGER NOT NULL,segment INTEGER NOT NULL,forward INTEGER NOT NULL,section_id TEXT NOT NULL REFERENCES section(id),geometry_evidence TEXT NOT NULL CHECK(length(geometry_evidence)>0),PRIMARY KEY(region,version,feature,segment,forward),FOREIGN KEY(region,version,feature,segment,forward) REFERENCES map_candidate(region,version,feature,segment,forward));
CREATE VIEW unmapped AS SELECT c.* FROM map_candidate c LEFT JOIN mapping m USING(region,version,feature,segment,forward) WHERE m.section_id IS NULL;
CREATE VIEW unrepresented_section AS SELECT s.id,v.version FROM section s CROSS JOIN (SELECT DISTINCT version FROM map_candidate) v WHERE NOT EXISTS(SELECT 1 FROM mapping m WHERE m.section_id=s.id AND m.version=v.version);
-- These views are necessary but not sufficient release gates: independent official
-- network and complete motor-road inventory reconciliation are mandatory.
