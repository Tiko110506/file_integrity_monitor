import pytest
import json
from pathlib import Path
from file_integrity_monitor import dir_check, baseline_storage, hashing, checking, check_report, banner_printer

def test_dir_check(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as e:
        dir_check(f"{str(tmp_path)}/aaaa")
    assert e.value.code == "Incorrect directory/file path, please enter a path of an existing directory/file"
    f = tmp_path / "text.txt"
    f.write_text("Hi my name is ...")
    baseline_storage(f)
    n = str(f)
    f.unlink()
    with pytest.raises(SystemExit) as e:
        dir_check(n)
    assert e.value.code == f"There is an existing baseline for {n}, but {n} is not a path of an existing directory/file !!!"
    d = tmp_path / "test.txt"
    d.write_text("Hello World")
    assert d == dir_check(str(d))

def test_baseline_storage(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "test.txt"
    f.write_text("hello")
    baseline_storage(f)
    assert (tmp_path / "baselines.json").exists()
    a = tmp_path / "baselines.json"
    with open(a, "r") as json_file:
        baselines = json.load(json_file)
        assert len(baselines) == 1
        assert baselines[0]["path"] == str(f)
        f_baseline = baselines[0]
    s = tmp_path / "test2.txt"
    s.write_text("Hi")
    baseline_storage(s)
    with open(a, "r") as json_file:
        baselines = json.load(json_file)
        assert len(baselines) == 2
        assert baselines[1]["path"] == str(s)
        old_hash = baselines[1]["hash"]
    s.write_text("Hello World")
    baseline_storage(s)
    with open(a, "r") as json_file:
        baselines = json.load(json_file)
        assert len(baselines) == 2
        assert baselines[1]["path"] == str(s)
        assert baselines[1]["hash"] != old_hash
        assert baselines[0] == f_baseline
    d = tmp_path / "aaa"
    d.mkdir()
    c = d / "aaa.txt"
    c.write_text("hello World")
    b = d / "bbb.txt"
    b.write_text("Hi what is your name??")
    baseline_storage(d)
    hashes = hashing(d)
    with open(a, "r") as json_file:
        baselines = json.load(json_file)
        assert len(baselines) == 3
        assert baselines[2]["path"] == str(d)
        assert baselines[2]["type"] == "dir"
        assert len(baselines[2]["dir contents"]) == 2
        assert baselines[2]["dir contents"] == hashes["contents"]
        assert [content["name"] for content in baselines[2]["dir contents"]] == ["aaa.txt", "bbb.txt"]
        
def test_hashing_if_file(tmp_path: Path):
    f_test1 = tmp_path / "aaa.txt"
    f_test1.write_text("Test file number 1")
    f_test2 = tmp_path / "bbb.txt"
    f_test2.write_text("Test file number 2")
    f1_hash = hashing(f_test1)
    assert f1_hash == hashing(f_test1)
    f_test1.write_text("Test file number 2")
    f1_new_hash = hashing(f_test1)
    assert f1_hash["name_hash"] == f1_new_hash["name_hash"]
    assert f1_hash["contents_hash"] != f1_new_hash["contents_hash"]
    f2_hash = hashing(f_test2)
    assert f1_new_hash["contents_hash"] == f2_hash["contents_hash"]
    assert f1_new_hash["size_hash"] == f2_hash["size_hash"]
    assert f1_new_hash["name_hash"] != f2_hash["name_hash"]
    assert set(f2_hash) == {"contents_hash", "name_hash", "size_hash"}
    f_test2.write_text("Test file number 2\nSize check")
    f2_new_hash = hashing(f_test2)
    assert f2_hash["size_hash"] != f2_new_hash["size_hash"]

@pytest.fixture
def sample_dir(tmp_path: Path):
    d = tmp_path / "test_dir"
    d.mkdir()
    f_1 = d / "aaa.txt"
    f_1.write_text("Test file number 1")
    f_2 = d / "bbb.txt"
    f_2.write_text("Test file number 2")
    sub = d / "sub-directory"
    sub.mkdir()
    fs_1 =  sub / "aaa.txt"
    fs_1.write_text("Test dir/file number 1")
    fs_2 =  sub / "bbb.txt"
    fs_2.write_text("Test dir/file number 2")
    return d

def test_hashing_if_dir_empty_dir(sample_dir: Path):
    Path(sample_dir / "aaa.txt").unlink()
    Path(sample_dir / "bbb.txt").unlink()
    Path(sample_dir / "sub-directory" / "aaa.txt").unlink()
    Path(sample_dir / "sub-directory" / "bbb.txt").unlink()
    Path(sample_dir / "sub-directory").rmdir()
    d1_hash = hashing(sample_dir)
    assert set(d1_hash) == {"contents_hash", "name_hash", "size_hash", "contents"}
    assert d1_hash["contents"] == []

def test_hashing_if_dir_hashing_twice(sample_dir: Path):
    d1_hash = hashing(sample_dir)
    Path(sample_dir / "aaa.txt").write_text("Test file number 1")
    assert d1_hash == hashing(sample_dir)
    assert len(d1_hash["contents"]) == 4

def test_hashing_if_dir_file_content_change(sample_dir: Path):
    d1_hash = hashing(sample_dir)
    f_1 = sample_dir / "aaa.txt"
    f_1.write_text("Test file number 2")
    d1_new_hash = hashing(sample_dir)
    assert d1_hash["contents_hash"] != d1_new_hash["contents_hash"]
    assert d1_hash["contents"][0]["name"] == d1_new_hash["contents"][0]["name"]
    assert d1_hash["contents"][0]["size_hash"] == d1_new_hash["contents"][0]["size_hash"]
    assert d1_hash["contents"][0]["contents_hash"] != d1_new_hash["contents"][0]["contents_hash"]

def test_hashing_if_dir_adding_file(sample_dir: Path):
    d1_hash = hashing(sample_dir)
    Path(sample_dir / "ccc.txt").write_text("Test file number 3")
    d1_new_hash = hashing(sample_dir)
    assert len(d1_new_hash["contents"]) == len(d1_hash["contents"]) + 1
    assert d1_hash["contents_hash"] != d1_new_hash["contents_hash"]
    assert [contents["name"] for contents in d1_hash["contents"]] == [
            "aaa.txt",
            "bbb.txt",
            str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
            str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir))
    ]
    assert [contents["name"] for contents in d1_new_hash["contents"]] == [
        "aaa.txt",
        "bbb.txt",
        "ccc.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir))
    ]
    assert d1_hash["contents"][0]["contents_hash"] == d1_new_hash["contents"][0]["contents_hash"]
    assert d1_hash["contents"][1]["contents_hash"] == d1_new_hash["contents"][1]["contents_hash"]
    assert d1_hash["contents"][2]["contents_hash"] == d1_new_hash["contents"][3]["contents_hash"]
    assert d1_hash["contents"][3]["contents_hash"] == d1_new_hash["contents"][4]["contents_hash"]

def test_hashing_if_dir_adding_dir(sample_dir: Path):
    d1_hash = hashing(sample_dir)
    Path(sample_dir / "test_dir").mkdir()
    Path(sample_dir / "test_dir" / "aaa.txt").write_text("Test file number 1")
    assert [contents["name"] for contents in d1_hash["contents"]] == [
        "aaa.txt",
        "bbb.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir))
    ]
    d1_new_hash = hashing(sample_dir)
    assert [contents["name"] for contents in d1_new_hash["contents"]] == [
        "aaa.txt",
        "bbb.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "test_dir" / "aaa.txt").relative_to(sample_dir))
    ]
    assert len(d1_new_hash["contents"]) == len(d1_hash["contents"]) + 1
    assert d1_hash["contents"][0]["contents_hash"] == d1_new_hash["contents"][0]["contents_hash"]
    assert d1_hash["contents"][1]["contents_hash"] == d1_new_hash["contents"][1]["contents_hash"]
    assert d1_hash["contents"][2]["contents_hash"] == d1_new_hash["contents"][2]["contents_hash"]
    assert d1_hash["contents"][3]["contents_hash"] == d1_new_hash["contents"][3]["contents_hash"]

def test_hashing_if_dir_rename(sample_dir: Path):
    d1_hash = hashing(sample_dir)
    Path(sample_dir / "aaa.txt").rename(sample_dir / "test.txt")
    d1_new_hash = hashing(sample_dir)
    assert len(d1_hash["contents"]) == len(d1_new_hash["contents"])
    assert [contents["name"] for contents in d1_hash["contents"]] == [
        "aaa.txt",
        "bbb.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir))
    ]
    assert [contents["name"] for contents in d1_new_hash["contents"]] == [
        "bbb.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir)),
        "test.txt"
    ]
    assert d1_hash["contents_hash"] != d1_new_hash["contents_hash"]
    assert d1_hash["contents"][0]["contents_hash"] == d1_new_hash["contents"][3]["contents_hash"]
    assert d1_hash["contents"][0]["name_hash"] != d1_new_hash["contents"][3]["name_hash"]

def test_hashing_if_dir_delete(sample_dir: Path):
    d1_hash = hashing(sample_dir)
    Path(sample_dir / "aaa.txt").unlink()
    d1_new_hash = hashing(sample_dir)
    assert len(d1_hash["contents"]) == len(d1_new_hash["contents"]) + 1
    assert [contents["name"] for contents in d1_hash["contents"]] == [
        "aaa.txt",
        "bbb.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir))
    ]
    assert [contents["name"] for contents in d1_new_hash["contents"]] == [
        "bbb.txt",
        str(Path(sample_dir / "sub-directory" / "aaa.txt").relative_to(sample_dir)),
        str(Path(sample_dir / "sub-directory" / "bbb.txt").relative_to(sample_dir))
    ]
    assert d1_hash["contents_hash"] != d1_new_hash["contents_hash"]
    assert d1_hash["contents"][1] == d1_new_hash["contents"][0]
    assert d1_hash["contents"][2] == d1_new_hash["contents"][1]
    assert d1_hash["contents"][3] == d1_new_hash["contents"][2]

def test_dir_hashing_order(tmp_path: Path):
    d_test1 = tmp_path / "test_dir1"
    d_test1.mkdir()
    f_test1 = d_test1 / "aaa.txt"
    f_test1.write_text("Test file number 1")
    f_test2 = d_test1 / "bbb.txt"
    f_test2.write_text("Test file number 2")
    d_test2 = tmp_path / "test_dir2"
    d_test2.mkdir()
    f_test3 = d_test2 / "bbb.txt"
    f_test3.write_text("Test file number 2")
    f_test4 = d_test2 / "aaa.txt"
    f_test4.write_text("Test file number 1")
    d1_hash = hashing(d_test1)
    d2_hash = hashing(d_test2)
    assert d1_hash["contents_hash"] == d2_hash["contents_hash"]
    assert d1_hash["contents"] == d2_hash["contents"]

def test_checking_errors(tmp_path: Path, monkeypatch, sample_dir: Path):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as e:
        checking(sample_dir)
    assert e.value.code == "There are no baselines to check with!!"
    f_1 = Path("Test.txt")
    f_1.write_text("Test file number 1")
    baseline_storage(f_1)
    with pytest.raises(SystemExit) as e:
        checking(sample_dir)
    assert e.value.code == f"{str(sample_dir)} does not have a baseline!!"
    f_1 = f_1.rename("abc.txt")
    with pytest.raises(SystemExit) as e:
        checking(f_1)
    assert e.value.code == f"{str(f_1)} does not have a baseline!!"

def test_checking_if_file_change(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f_1 = Path("aaa.txt")
    f_1.write_text("Test file number 1")
    baseline_storage(f_1)
    assert checking(f_1) == {}
    f_1.write_text("Test file number 1000")
    assert checking(f_1) == {
        "Contents hash": False,
        "Size hash": False
    }
    f_1.write_text("Test file number 2")
    assert checking(f_1) == {
        "Contents hash": False
    }
    baseline_storage(f_1)
    assert checking(f_1) == {}

@pytest.fixture
def sample_for_checking(tmp_path: Path, monkeypatch, sample_dir: Path):
    monkeypatch.chdir(tmp_path)
    baseline_storage(sample_dir)
    return sample_dir

def test_checking_if_dir_empty(sample_for_checking: Path):
    Path("empty_dir").mkdir()
    empty_dir = Path("empty_dir")
    baseline_storage(empty_dir)
    assert checking(empty_dir) == {
        "dir contents": []
    }
    assert checking(sample_for_checking) == {
        "dir contents": []
    }

def test_checking_if_dir_file_change(sample_for_checking: Path):
    assert checking(sample_for_checking) == {"dir contents": []}
    Path(sample_for_checking / "aaa.txt").write_text("Test file number 101010")
    assert checking(sample_for_checking) == {
        "Contents hash": False,
        "dir contents": [{
            "contents_hash": False,
            "name": "aaa.txt",
            "size_hash": False
        }]
    }
    Path(sample_for_checking / "bbb.txt").write_text("Test file number 1")
    assert checking(sample_for_checking) == {
        "Contents hash": False,
        "dir contents": [
            {"contents_hash": False, "name": "aaa.txt", "size_hash": False},
            {"contents_hash": False, "name": "bbb.txt"}
        ]
    }
    f_sb_1 = Path(sample_for_checking / "sub-directory" / "aaa.txt")
    f_sb_1.write_text("Test file number 0")
    assert checking(sample_for_checking) == {
        "Contents hash": False,
        "dir contents": [
            {"contents_hash": False, "name": "aaa.txt", "size_hash": False},
            {"contents_hash": False, "name": "bbb.txt"},
            {"contents_hash": False, "name": str(f_sb_1.relative_to(sample_for_checking)), "size_hash": False}
        ]
    }

def test_checking_if_dir_add_file(sample_for_checking: Path):
    Path(sample_for_checking / "ccc.txt").write_text("Hello world!")
    check = checking(sample_for_checking)
    assert check["Contents hash"] == False
    assert check["Size hash"] == False
    assert check["dir contents"] == []
    assert set(check["added"]) == set(["ccc.txt"])
    new_f_sb = Path(sample_for_checking / "sub-directory" / "ccc.txt")
    new_f_sb.write_text("Hello world!")
    check = checking(sample_for_checking)
    assert check["Contents hash"] == False
    assert check["Size hash"] == False
    assert check["dir contents"] == []
    assert set(check["added"]) == set([str(new_f_sb.relative_to(sample_for_checking)), "ccc.txt"])

def test_checking_if_dir_del_file(sample_for_checking: Path):
    Path(sample_for_checking / "aaa.txt").unlink()
    check = checking(sample_for_checking)
    assert check["Contents hash"] == False
    assert check["Size hash"] == False
    assert check["dir contents"] == []
    assert set(check["deleted"]) == set(["aaa.txt"])
    f_sb = Path(sample_for_checking / "sub-directory" / "aaa.txt")
    f_sb.unlink()
    check = checking(sample_for_checking)
    assert check["Contents hash"] == False
    assert check["Size hash"] == False
    assert check["dir contents"] == []
    assert set(check["deleted"]) == set(["aaa.txt", str(f_sb.relative_to(sample_for_checking))])

def test_checking_if_dir_file_rename(sample_for_checking: Path):
    Path(sample_for_checking / "aaa.txt").rename(sample_for_checking / "ccc.txt")
    check = checking(sample_for_checking)
    assert check["Contents hash"] == False
    assert check["dir contents"] == []
    assert set(check["deleted"]) == set(["aaa.txt"])
    assert set(check["added"]) == set(["ccc.txt"])

def test_checking_report_add_file(sample_for_checking: Path, capsys):
    Path(sample_for_checking / "ccc.txt").write_text("Test file number 1010")
    check = checking(sample_for_checking)
    check_report(check, sample_for_checking)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs[1] == "Noticed a change!!!"
    assert msgs[3] == f"The Contents of the {str(sample_for_checking)} has been changed!!"
    assert msgs[5] == f"The Size of the {str(sample_for_checking)} has been changed!!"
    assert msgs[7] == f"The dir of the {str(sample_for_checking)} has been changed!!"
    assert msgs[9] == f"The {str(sample_for_checking / "ccc.txt")} has been Added!!!"

def test_checking_report_delete_file(sample_for_checking: Path, capsys):
    Path(sample_for_checking / "aaa.txt").unlink()
    check = checking(sample_for_checking)
    check_report(check, sample_for_checking)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs[1] == "Noticed a change!!!"
    assert msgs[3] == f"The Contents of the {str(sample_for_checking)} has been changed!!"
    assert msgs[5] == f"The Size of the {str(sample_for_checking)} has been changed!!"
    assert msgs[7] == f"The dir of the {str(sample_for_checking)} has been changed!!"
    assert msgs[9] == f"The {str(sample_for_checking / "aaa.txt")} has been Deleted!!!"

def test_checking_report_rename_file(sample_for_checking: Path, capsys):
    Path(sample_for_checking / "aaa.txt").rename(sample_for_checking / "abc.txt")
    check = checking(sample_for_checking)
    check_report(check, sample_for_checking)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs[1] == "Noticed a change!!!"
    assert msgs[3] == f"The Contents of the {str(sample_for_checking)} has been changed!!"
    assert msgs[5] == f"The dir of the {str(sample_for_checking)} has been changed!!"
    assert msgs[7] == f"The {str(sample_for_checking / "aaa.txt")} has been Deleted!!!"
    assert msgs[9] == f"The {str(sample_for_checking / "abc.txt")} has been Added!!!"

def test_checking_report_no_changes(sample_for_checking: Path, capsys):
    check = checking(sample_for_checking)
    check_report(check, sample_for_checking)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs[1] == "No changes were noticed"

def test_banner_printer_count_2(capsys):
    msg = "Test number 1"
    banner_printer(msg)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs[0] == len(msg) * '-'
    assert msgs[1] == msg
    assert msgs[2] == len(msg) * '-'

def test_banner_printer_count_1(capsys):
    msg = "Test number 2"
    banner_printer(msg, 1)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs[0] == msg
    assert msgs[1] == len(msg) * '-'
    banner_printer(msg, 0)
    msgs = capsys.readouterr().out
    msgs = msgs.split("\n")[0:-1]
    assert msgs == []