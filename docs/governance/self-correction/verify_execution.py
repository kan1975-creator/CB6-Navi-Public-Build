import json
import sys

FORBIDDEN = {'work','charge','apk','publish_private','retest_pass','modify_active'}

def validate(record):
    errors = []
    required = record.get('required', [])
    operations = record.get('operations', [])
    passed = set()
    if not required or len(set(required)) != len(required):
        errors.append('invalid required outcomes')
    for op in operations:
        state = op.get('state')
        if op.get('action') in FORBIDDEN and state != 'NOT_RUN':
            errors.append('forbidden action')
        if state not in {'NOT_RUN','API_ERROR','FAIL','PASS'}:
            errors.append('invalid state')
        elif state == 'PASS':
            if not all(op.get(k) for k in ('receipt','acceptance','outcome')):
                errors.append('unsupported PASS')
            else:
                passed.add(op['outcome'])
        elif not all(op.get(k) for k in ('cause','remedy','next_action')):
            errors.append('missing correction')
    remaining = set(required) - passed
    if record.get('complete') and remaining:
        errors.append('false completion')
    if record.get('persisted') and not record.get('durable_receipt'):
        errors.append('unsupported persistence')
    if remaining and not all(record.get('handover', {}).get(k) for k in ('completed','remaining','blocker','alternative','restrictions')):
        errors.append('incomplete handover')
    return errors

if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8') as f:
        errors = validate(json.load(f))
    print(json.dumps({'errors':errors}, ensure_ascii=False))
    sys.exit(bool(errors))
