"""Build proposed files only, never install or overwrite the existing skills."""
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
from suite import SRC, ROOT, files

with ZipFile(ROOT.parent/'candidates.zip', 'x', ZIP_DEFLATED) as archive:
    for source in sorted(SRC.iterdir()):
        if not source.is_dir():
            continue
        name = source.name
        if name=='check-decisions':
            package = {'SKILL.md':ROOT.parent/'confirm/candidate.md'}
        else:
            package = files(name,'B')
            revised = ROOT.parent/'retest'/name/'candidate/candidate.md'
            if revised.exists():
                package['SKILL.md'] = revised
        assert package['SKILL.md'].read_text().startswith('---\nname: '+name+'\n')
        for k,p in sorted(package.items()):
            archive.write(p, 'candidates/'+name+'/'+k)
