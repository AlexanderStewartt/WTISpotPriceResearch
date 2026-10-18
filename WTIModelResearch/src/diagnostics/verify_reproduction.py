"""Actually rerun the offline audit and require byte-identical numeric tables."""
import sys
from src.common import sha, timestamp
from src.diagnostics.io import OUT, originals, write_json
from src.diagnostics.run import main

def verify():
    before = {p.name: sha(p) for p in (OUT / 'tables').glob('*.csv')}
    protected = originals()
    sys.argv = ['src.diagnostics.run', '--offline']
    main()
    after = {p.name: sha(p) for p in (OUT / 'tables').glob('*.csv')}
    changed = sorted(set(before) ^ set(after))
    changed += [name for name in before.keys() & after.keys() if before[name] != after[name]]
    assert not changed, changed
    assert originals() == protected, 'Protected original files changed'
    write_json('reproduction_check.json', {
        'completed_at': timestamp(), 'command': '.venv/Scripts/python.exe -m src.diagnostics.run --offline',
        'actual_full_offline_rerun': True, 'numeric_csv_tables_compared': len(before),
        'comparison': 'byte-identical SHA-256', 'changed_tables': changed,
        'protected_original_files_unchanged': len(protected), 'table_sha256': after,
        'excluded_from_determinism_comparison': 'timestamps and SVG generation metadata',
    })
    print(f'Offline reproduction passed: {len(before)} byte-identical CSV tables.', flush=True)

if __name__ == '__main__':
    verify()
