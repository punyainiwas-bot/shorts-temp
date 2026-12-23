import json
from asset_intelligence.collectors import ambientcg, github_repo, opengameart, polyhaven
from asset_intelligence.collectors.base import build
from .helpers import FakeHttp

PH_ASSETS = {'armchair_01': {'name': 'Armchair 01', 'type': 2, 'categories': ['furniture', 'seating'], 'tags': ['chair', 'sofa'], 'authors': {'Rob': 'All'}, 'download_count': 900, 'attributes': {}},
             'hospital_bed_02': {'name': 'Hospital Bed 02', 'type': 2, 'categories': ['medical'], 'tags': ['bed', 'hospital'], 'authors': {'Jane': 'All'}, 'download_count': 50, 'attributes': {}}}
PH_FILES = {'gltf': {'1k': {'gltf': {'url': 'https://dl.polyhaven.org/armchair_01_1k.gltf', 'md5': 'aa', 'size': 10, 'include': {'armchair_01.bin': {'url': 'https://dl/a.bin', 'md5': 'bb', 'size': 5}, 'textures/arm_diff_1k.jpg': {'url': 'https://dl/d.jpg', 'md5': 'cc', 'size': 7}}}}, '2k': {'gltf': {'url': 'https://x/2k.gltf'}}}}


def test_polyhaven_discover_resolve_incremental():
    http = FakeHttp({'https://api.polyhaven.com/assets?type=models': PH_ASSETS, 'https://api.polyhaven.com/files/armchair_01': PH_FILES})
    col = build('polyhaven', {'class': 'polyhaven', 'types': ['models'], 'resolution': '1k', 'licence_url': 'https://polyhaven.com/license'}, http)
    c = list(col.discover(10)); assert [x.source_asset_id for x in c] == ['armchair_01', 'hospital_bed_02']      # most downloaded first
    assert c[0].category == 'props' and c[0].style_hint == 'photorealistic' and c[0].evidence_urls == ['https://polyhaven.com/license'] and 'Powered by Poly Haven' in c[0].attribution
    assert [x.source_asset_id for x in col.discover(10, known={'armchair_01'})] == ['hospital_bed_02']
    r = col.resolve(c[0]); assert [f.filename for f in r.files] == ['armchair_01_1k.gltf', 'armchair_01.bin', 'textures/arm_diff_1k.jpg'] and r.files[0].md5 == 'aa'


def test_polyhaven_hdri_and_texture_files():
    http = FakeHttp({'https://api.polyhaven.com/files/sky': {'hdri': {'1k': {'hdr': {'url': 'https://dl/sky_1k.hdr', 'md5': 'm', 'size': 3}}}},
                     'https://api.polyhaven.com/files/rock': {'Diffuse': {'1k': {'jpg': {'url': 'https://dl/rd.jpg', 'md5': 'a', 'size': 1}}}, 'nor_gl': {'1k': {'png': {'url': 'https://dl/rn.png', 'md5': 'b', 'size': 1}}}}})
    col = build('polyhaven', {'class': 'polyhaven', 'resolution': '1k'}, http)
    from asset_intelligence.collectors.base import AssetCandidate
    h = col.resolve(AssetCandidate('p', 'sky', 'Sky', meta={'type': 'hdris'})); assert [(f.filename, f.role) for f in h.files] == [('sky_1k.hdr', 'hdri')]
    t = col.resolve(AssetCandidate('p', 'rock', 'Rock', meta={'type': 'textures'})); assert {f.role for f in t.files} == {'map:Diffuse', 'map:nor_gl'}


def test_ambientcg_v3_v2_and_unknown_shapes():
    v3 = {'assets': [{'id': 'Bricks001', 'title': 'Bricks 001', 'tags': ['brick', {'name': 'wall'}], 'downloads': [{'attribute': '1K-JPG', 'url': 'https://ambientcg.com/get?file=Bricks001_1K-JPG.zip', 'size': 99}, {'attribute': '2K-JPG', 'url': 'https://x/2k.zip'}]}]}
    http = FakeHttp({'https://ambientCG.com/api/v3/assets?type=material&limit=20&offset=0&sort=latest&include=title,tags,downloads,previews,type,maps,shortDescription': v3})
    col = build('ambientcg', {'class': 'ambientcg', 'types': ['material'], 'resolution': '1K'}, http)
    c = list(col.discover(5)); assert c[0].source_asset_id == 'Bricks001' and c[0].files[0].url.endswith('Bricks001_1K-JPG.zip') and c[0].tags == ['brick', 'wall'] and c[0].category == 'materials'
    v2 = {'foundAssets': [{'assetId': 'Metal049A', 'displayName': 'Metal 049 A', 'tags': ['metal'], 'downloadFolders': {'default': {'downloadFiletypeCategories': {'zip': {'downloads': [{'fullDownloadPath': 'https://ambientcg.com/get?file=Metal049A_1K-PNG.zip', 'attribute': '1K-PNG', 'size': 5}]}}}}}]}
    http2 = FakeHttp({'https://ambientcg.com/api/v2/full_json?type=Material&limit=20&offset=0&sort=Latest&include=downloadData,tagData,previewData': v2})
    c2 = list(build('ambientcg', {'class': 'ambientcg', 'types': ['material'], 'resolution': '1K'}, http2).discover(5)); assert c2 and c2[0].files and c2[0].files[0].url.endswith('Metal049A_1K-PNG.zip')


OGA_HTML = '''<html><head><title>Universal Animation Library | OpenGameArt.org</title></head><body><h1>Universal Animation Library</h1>
<div>Art Type:</div><div>3D Art</div><div>Tags:</div><div>animation, library, retarget</div><div>License(s):</div><div>CC0</div><div>Author:</div><div>quaternius</div>
<div>File(s):</div><a href="/sites/default/files/universal_animation_librarystandard.zip">zip</a> 14.5 Mb <a href="/sites/default/files/preview.png">p</a></body></html>'''


def test_opengameart_parse_and_filters():
    p = opengameart.parse_page(OGA_HTML, 'https://opengameart.org/content/universal-animation-library')
    assert p['title'] == 'Universal Animation Library' and p['author'] == 'quaternius' and p['art_type'] == '3D Art' and p['files'] == ['https://opengameart.org/sites/default/files/universal_animation_librarystandard.zip']
    http = FakeHttp({'https://opengameart.org/content/universal-animation-library': OGA_HTML, 'https://opengameart.org/content/some-2d': OGA_HTML.replace('3D Art', '2D Art'),
                     'https://opengameart.org/content/other-author': OGA_HTML.replace('quaternius', 'someone')})
    cfg = {'class': 'opengameart', 'author': 'quaternius', 'packs': ['https://opengameart.org/content/universal-animation-library', 'https://opengameart.org/content/some-2d', 'https://opengameart.org/content/other-author']}
    c = list(build('quaternius', cfg, http).discover(10)); assert [x.source_asset_id for x in c] == ['universal-animation-library'] and c[0].category == 'animations' and c[0].files[0].fmt == 'zip'


def test_github_repo_asset_folders_need_own_evidence():
    tree = {'tree': [{'type': 'blob', 'path': 'models/a/a.glb', 'size': 9}, {'type': 'blob', 'path': 'models/a/LICENSE.txt', 'size': 3}, {'type': 'blob', 'path': 'models/b/b.glb', 'size': 9}, {'type': 'blob', 'path': 'LICENSE', 'size': 3}, {'type': 'blob', 'path': 'docs/readme.md'}]}
    http = FakeHttp({'https://api.github.com/repos/o/r/git/trees/main?recursive=1': tree, 'https://api.github.com/repos/o/r/license': {'license': {'spdx_id': 'CC0-1.0'}}})
    col = build('github', {'class': 'github_repo', 'repos': [{'repo': 'o/r', 'path_glob': 'models/*', 'category': 'props'}]}, http)
    c = {x.name: x for x in col.discover(10)}
    assert c['a'].evidence_urls == ['https://raw.githubusercontent.com/o/r/main/models/a/LICENSE.txt'] and not c['a'].meta['no_evidence']
    assert c['b'].evidence_urls == [] and c['b'].meta['no_evidence'] and c['b'].meta['repo_spdx_informational_only'] == 'CC0-1.0'   # folder b has no licence file: the repo licence does not count
