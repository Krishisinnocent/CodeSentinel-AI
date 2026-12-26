"""Read-only analyzers; never execute repository code or configuration."""
import json
import os
import re
import hashlib
from pathlib import Path
from collections import Counter
from .base import Analyzer, CommonFinding, EXCLUDE_DIRS, run_command, find_binary

LANGUAGES = {'.py':'python','.js':'javascript','.jsx':'javascript','.ts':'typescript','.tsx':'tsx','.java':'java','.go':'go','.rs':'rust','.php':'php','.c':'c','.cpp':'cpp','.rb':'ruby'}

def source_files(root):
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS and not (Path(directory)/d).is_symlink())
        for name in sorted(files):
            p = Path(directory)/name
            if not p.is_symlink() and p.suffix in LANGUAGES and p.stat().st_size <= 500000:
                yield p

def finding(tool, rule, root, p, line, message, category, severity='medium'):
    return CommonFinding(tool, rule, severity, p.resolve().relative_to(root.resolve()).as_posix(), line, line, message, category)

class ESLintAnalyzer(Analyzer):
    name = 'eslint'
    def run(self, root):
        files = [str(p.resolve()) for p in source_files(root) if p.suffix in ('.js','.jsx')]
        out = []
        config = Path(__file__).parent/'config'/'eslint.config.mjs'
        for i in range(0,len(files),50):
            proc = run_command([find_binary('eslint'),'--no-config-lookup','--config',str(config.resolve()),'--format','json',*files[i:i+50]],root,120,(0,1))
            for item in json.loads(proc.stdout):
                for m in item['messages']:
                    out.append(finding(self.name,m.get('ruleId') or 'parse-error',root,Path(item['filePath']),m.get('line'),m['message'],'code_smell','medium' if m['severity']==2 else 'low'))
        return out

class StructureAnalyzer(Analyzer):
    name = 'tree-sitter'
    def __init__(self): self.metadata = {}
    def run(self, root):
        from tree_sitter_language_pack import get_parser
        out=[]; structures=[]; languages=Counter(); errors=[]
        functions={'function_definition','function_declaration','method_definition','method_declaration','arrow_function','function_item','constructor_declaration'}
        branches={'if_statement','for_statement','while_statement','catch_clause','case_clause','conditional_expression','elif_clause','for_in_statement','match_arm','except_clause','switch_case'}
        for p in source_files(root):
            lang=LANGUAGES[p.suffix]; languages[lang]+=1
            try: tree=get_parser(lang).parse(p.read_bytes())
            except Exception as exc: errors.append({'file':p.relative_to(root).as_posix(),'error':str(exc)[:200]}); continue
            symbols=[]; counts=Counter(); stack=[(tree.root_node,None)]; metrics=[]
            while stack:
                n, owner=stack.pop(); counts[n.type]+=1
                if n.type in functions or 'class_definition'==n.type or 'class_declaration'==n.type or 'import' in n.type:
                    name=n.child_by_field_name('name')
                    symbol={'type':n.type,'name':name.text.decode('utf8','replace')[:150] if name else None,'line':n.start_point.row+1,'end_line':n.end_point.row+1}
                    symbols.append(symbol)
                    if n.type in functions: owner=dict(symbol,complexity=1); metrics.append(owner)
                if owner is not None and n.type in branches: owner['complexity']+=1
                stack.extend((c,owner) for c in reversed(n.named_children))
            for m in metrics:
                if m['complexity']>10: out.append(finding(self.name,'high-complexity',root,p,m['line'],f"Estimated cyclomatic complexity: {m['complexity']}",'complexity'))
            structures.append({'file':p.relative_to(root).as_posix(),'language':lang,'symbols':symbols,'ast_node_counts':dict(counts),'ast_root':tree.root_node.type,'parse_errors':tree.root_node.has_error,'functions':metrics})
        self.metadata={'languages':dict(languages),'files':structures,'errors':errors}
        return out

class DependencyAnalyzer(Analyzer):
    name='dependencies'
    def __init__(self): self.metadata={}
    def run(self,root):
        out=[]; inventory=[]
        for directory,dirs,files in os.walk(root):
            dirs[:]=[d for d in dirs if d not in EXCLUDE_DIRS and not (Path(directory)/d).is_symlink()]
            for filename in ('package.json','requirements.txt'):
                p=Path(directory)/filename
                if filename not in files or p.is_symlink() or p.stat().st_size>500000: continue
                try:
                    if filename=='package.json':
                        data=json.loads(p.read_text()); deps=[(k,str(v)) for group in ('dependencies','devDependencies','optionalDependencies') for k,v in data.get(group,{}).items()]
                    else: deps=[(re.split(r'[<>=!~;\[]',s)[0].strip(),s) for line in p.read_text().splitlines() if (s:=line.strip()) and not s.startswith(('#','-'))]
                except (ValueError, OSError, AttributeError):
                    out.append(finding(self.name,'invalid-manifest',root,p,None,'Unable to parse dependency manifest','dependency')); continue
                for name,version in deps:
                    inventory.append({'file':p.relative_to(root).as_posix(),'name':name,'version':version})
                    if version in ('*','latest') or version==name: out.append(finding(self.name,'unpinned-dependency',root,p,None,f'{name} has no fixed version','dependency','low'))
        self.metadata={'inventory':inventory}; return out

class DuplicateAnalyzer(Analyzer):
    name='duplicates'
    def run(self,root):
        seen={}; out=[]
        for p in source_files(root):
            lines=[(i,' '.join(s.split())) for i,s in enumerate(p.read_text(errors='replace').splitlines(),1) if s.strip() and not s.strip().startswith(('#','//'))]
            i=0
            while i+8<=len(lines):
                block=lines[i:i+8]; key=hashlib.sha256('\n'.join(s for _,s in block).encode()).digest(); previous=seen.get(key)
                if previous and (previous[0]!=p or abs(previous[1]-block[0][0])>=8):
                    out.append(finding(self.name,'duplicate-block',root,p,block[0][0],f'8 matching lines also in {previous[0].relative_to(root)}:{previous[1]}','duplicate','low')); i+=8
                else: seen.setdefault(key,(p,block[0][0])); i+=1
        return out
