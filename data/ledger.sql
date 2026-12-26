-- Fictional portfolio data. Amounts are in paise, after taxes are excluded.
CREATE TABLE customer (
    id TEXT PRIMARY KEY, name TEXT NOT NULL,
    prior_status TEXT NOT NULL, prior_reference TEXT NOT NULL
);
CREATE TABLE entry (
    ref TEXT PRIMARY KEY, customer TEXT NOT NULL REFERENCES customer(id),
    posted TEXT NOT NULL, paise INTEGER NOT NULL CHECK(paise <> 0)
);
INSERT INTO customer VALUES
 ('atlas','Atlas Traders','Settled','Credit note CN-0921 issued on 8 Oct 2026'),
 ('cedar','Cedar Retail','Under review','Finance is reviewing the Q3 statement'),
 ('nova','Nova Supplies','No rebate due','Net purchases were below the first tier');
INSERT INTO entry VALUES
 ('INV-1041','atlas','2026-10-05',12500000),
 ('INV-1132','atlas','2026-11-02',10500000),
 ('INV-1193','atlas','2026-11-21',9500000),
 ('REF-0128','atlas','2026-12-04',-2000000),
 ('INV-1262','atlas','2026-12-17',7500000),
 ('INV-1046','cedar','2026-10-08',25000000),
 ('INV-1156','cedar','2026-11-16',30000000),
 ('REF-0129','cedar','2026-12-07',-1000000),
 ('INV-1266','cedar','2026-12-19',5000000),
 ('INV-1096','nova','2026-10-27',3500000),
 ('INV-1175','nova','2026-11-20',5500000),
 ('REF-0132','nova','2026-12-12',-500000);
