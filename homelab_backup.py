#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, os, shutil, subprocess, tarfile, tempfile, time, tomllib
from pathlib import Path


def sha256(path: Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def load_config(path):
    with open(path,'rb') as f: return tomllib.load(f)


def run_backup(config_path):
    cfg=load_config(config_path); destination=Path(cfg['backup']['destination']).expanduser(); destination.mkdir(parents=True,exist_ok=True)
    name=cfg['backup'].get('name','homelab'); stamp=time.strftime('%Y%m%d-%H%M%S'); archive=destination/f'{name}-{stamp}.tar.gz'
    with tempfile.TemporaryDirectory() as td:
        stage=Path(td)/name; stage.mkdir()
        manifest={'created_at':stamp,'sources':[],'commands':[]}
        for item in cfg.get('source',[]):
            src=Path(item['path']).expanduser()
            if not src.exists():
                if item.get('required',True): raise FileNotFoundError(src)
                continue
            target=stage/'files'/item.get('name',src.name)
            target.parent.mkdir(parents=True,exist_ok=True)
            if src.is_dir(): shutil.copytree(src,target,symlinks=True)
            else: shutil.copy2(src,target)
            manifest['sources'].append({'name':item.get('name',src.name),'path':str(src)})
        for command in cfg.get('command',[]):
            result=subprocess.run(command['argv'],capture_output=True,text=True,timeout=command.get('timeout',60),check=False)
            target=stage/'commands'/f"{command['name']}.txt"; target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(result.stdout+'\nSTDERR:\n'+result.stderr,encoding='utf-8')
            manifest['commands'].append({'name':command['name'],'returncode':result.returncode})
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        with tarfile.open(archive,'w:gz') as tar: tar.add(stage,arcname=name)
    digest=sha256(archive); archive.with_suffix(archive.suffix+'.sha256').write_text(f'{digest}  {archive.name}\n',encoding='ascii')
    apply_retention(destination,name,int(cfg['backup'].get('keep',7)))
    print(archive); return archive


def apply_retention(destination,name,keep):
    archives=sorted(destination.glob(f'{name}-*.tar.gz'),key=lambda p:p.stat().st_mtime,reverse=True)
    for old in archives[max(0,keep):]:
        old.unlink(missing_ok=True); old.with_suffix(old.suffix+'.sha256').unlink(missing_ok=True)


def verify(archive):
    archive=Path(archive); side=archive.with_suffix(archive.suffix+'.sha256')
    expected=side.read_text().split()[0] if side.exists() else None; actual=sha256(archive)
    with tarfile.open(archive,'r:gz') as tar:
        for member in tar.getmembers():
            target=Path(member.name)
            if target.is_absolute() or '..' in target.parts: raise ValueError('Unsafe path in archive')
    if expected and expected != actual: raise ValueError('Checksum mismatch')
    print(f'OK {archive.name} sha256={actual}'); return True


def restore(archive,destination):
    verify(archive); destination=Path(destination); destination.mkdir(parents=True,exist_ok=True)
    with tarfile.open(archive,'r:gz') as tar: tar.extractall(destination,filter='data')
    print(destination)


def main(argv=None):
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('backup'); b.add_argument('config')
    v=sub.add_parser('verify'); v.add_argument('archive')
    r=sub.add_parser('restore'); r.add_argument('archive'); r.add_argument('destination')
    a=p.parse_args(argv)
    if a.cmd=='backup': run_backup(a.config)
    elif a.cmd=='verify': verify(a.archive)
    else: restore(a.archive,a.destination)
    return 0
if __name__=='__main__': raise SystemExit(main())
