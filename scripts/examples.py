"""Read the Parquet files with DuckDB. Usage: examples.py [TEXT_PARQUET_GLOB]"""
import sys
from pathlib import Path

import duckdb

CATALOG = Path(__file__).resolve().parent.parent / "parquet" / "catalog.parquet"
db = duckdb.connect()
db.execute(f"create view catalog as select * from '{CATALOG}'")

print("Captures by host")
db.sql("select host, count(*) as captures from catalog group by host order by captures desc limit 10").show()

print("PDFs with 'superfund' in the URL")
db.sql("""select url, length from catalog
          where status = 200 and mime = 'application/pdf' and url ilike '%superfund%'
          order by length desc limit 10""").show()

if len(sys.argv) > 1:
    db.execute(f"create view docs as select * from '{sys.argv[1]}'")
    print("Documents that mention Camp Lejeune")
    db.sql("select title, type, url from docs where text ilike '%camp lejeune%' limit 10").show()
