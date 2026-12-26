import fv_checks as fv
import uuid

def depex_cases():
    a=bytes([2])+uuid.UUID('1e5668e2-8481-11d4-bcf1-0080c73c8881').bytes_le
    b=bytes([2])+uuid.UUID('6441f818-6362-4e44-b570-7dba31dd2453').bytes_le
    assert fv.depex(a+b+bytes([3,8])) == ['Variable','VariableWrite','AND']
    assert fv.depex(bytes([6,8])) == ['TRUE']
    for data in (a, b[:12], a+b+bytes([8]), bytes([3,8]), bytes([6,8,8])):
        try:
            fv.depex(data)
        except ValueError:
            continue
        raise AssertionError('malformed DEPEX accepted')
    for op in (4, 3):
        tokens=fv.depex(a+b+bytes([op,8]))
        assert fv.requires_pair(tokens) == (op == 3)
    assert not fv.requires_pair(['Variable'])
    assert not fv.requires_pair(['Variable','VariableWrite','AND','NOT'])
    assert not fv.requires_pair(['Variable','VariableWrite','AND','FALSE','AND'])
    assert fv.requires_pair(['Variable','VariableWrite','AND','TRUE','AND'])


def fv_cases():
    import copy
    # Deliberately synthetic records, not firmware or evidence of a build.
    rows = {name: dict(kind=9 if name == 'application' else 7,
                       index={'variables': 4, 'bds': 6}.get(name),
                       depex=[] if name == 'application' else [['TRUE']], pe=name)
            for name in fv.BOOT_FILES}
    rows['registrar'].update(depex=[['Variable','VariableWrite',fv.PCD,'AND','AND']], app_ref=True)
    rows['variables']['depex'] = [[fv.PCD]]
    rows['bds']['depex'] = [sorted(fv.BDS_DEPS)+['AND']*4]
    fv.validate_boot(rows, 'application')
    for key, field, value in [('application','kind',7), ('application','pe','wrong'),
                              ('registrar','app_ref',False), ('registrar','index',2),
                              ('registrar','depex',[['Variable']]),
                              ('registrar','depex',[['Variable','VariableWrite','AND']]),
                              ('registrar','depex',[['Variable','VariableWrite',fv.PCD,'AND','OR']]),
                              ('registrar','depex',[['Variable',fv.PCD,'AND']]),
                              ('variables','depex',[['TRUE']]), ('bds','depex',[]),
                              ('bds','depex',[[fv.PCD]]), ('variables','index',7),
                              ('bds','index',None), ('bds','depex',[['TRUE'],['TRUE']])]:
        bad = copy.deepcopy(rows)
        bad[key][field] = value
        try:
            fv.validate_boot(bad, 'application')
        except AssertionError:
            continue
        raise AssertionError((key, field))
