from app.analyzers.extended import DependencyAnalyzer, DuplicateAnalyzer, StructureAnalyzer
import pytest

def test_dependencies(tmp_path):
    (tmp_path/'package.json').write_text('{"dependencies":{"demo":"*"}}')
    analyzer=DependencyAnalyzer()
    assert analyzer.run(tmp_path)[0].category=='dependency'
    assert analyzer.metadata['inventory'][0]['name']=='demo'

def test_duplicates(tmp_path):
    source='\n'.join(f'x{i} = {i}' for i in range(8))
    (tmp_path/'a.py').write_text(source)
    (tmp_path/'b.py').write_text(source)
    assert DuplicateAnalyzer().run(tmp_path)[0].category=='duplicate'

def test_structure(tmp_path):
    pytest.importorskip('tree_sitter_language_pack')
    (tmp_path/'a.py').write_text('import os\ndef demo():\n    if True:\n        return 1\n')
    analyzer=StructureAnalyzer(); analyzer.run(tmp_path)
    assert analyzer.metadata['files'][0]['functions'][0]['complexity']==2
