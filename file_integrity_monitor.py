from argparse import ArgumentParser
import json
import hashlib
import sys
from pathlib import Path


def dir_check(d: str) -> Path:
	d = Path(d)
	if not d.exists():
		try:
			t = 0
			with open("baselines.json", "r") as json_file:
				baselines = json.load(json_file)
				for baseline in baselines:
					if baseline["path"] == str(d):
						t = 1
						sys.exit(f"There is an existing baseline for {str(d)}, but {str(d)} is not a path of an existing directory/file !!!")
			if t == 0:
				raise FileNotFoundError()
		except FileNotFoundError:
			sys.exit("Incorrect directory/file path, please enter a path of an existing directory/file")
	return d

def baseline_storage(d: Path):
	try:
		with open("baselines.json", "r") as json_file:
			baselines = json.load(json_file)
			t = 0
			hashes = hashing(d)
			for baseline in baselines:
				if str(d) == baseline["path"]:
					baseline["hash"]["Contents hash"] = hashes["contents_hash"]
					baseline["hash"]["Name hash"] = hashes["name_hash"]
					baseline["hash"]["Size hash"] = hashes["size_hash"]
					if baseline["type"] == "dir":
						baseline["dir contents"] = hashes["contents"]
					banner_printer(f"Baseline updated for {str(d)}")
					t = 1
					break
			if t == 0:
				if d.is_file():
					baselines.append({
						"path": str(d),
						"hash": {
							"Contents hash": hashes["contents_hash"],
							"Name hash": hashes["name_hash"],
							"Size hash": hashes["size_hash"]
						},
						"type": "file"
					})
					banner_printer(f"Baseline created for {str(d)}")
				else:
					baselines.append({
						"path": str(d),
						"hash": {
							"Contents hash": hashes["contents_hash"],
							"Name hash": hashes["name_hash"],
							"Size hash": hashes["size_hash"]
						},
						"type": "dir",
						"dir contents": hashes["contents"]
					})
					banner_printer(f"Baseline created for {str(d)}")
		with open("baselines.json", "w") as json_file:
			json.dump(baselines, json_file, indent = 4)
			return True
	except FileNotFoundError:
		with open("baselines.json", "w") as json_file:
			hashes = hashing(d)
			if d.is_file():
				my_list = [{ 
					"path": str(d),
					"hash": {
						"Contents hash": hashes["contents_hash"],
						"Name hash": hashes["name_hash"],
						"Size hash": hashes["size_hash"]
					},
					"type": "file",
				}]
				banner_printer(f"Baseline created for {str(d)}")
			else:
				my_list = [{
					"path": str(d),
					"hash": {
						"Contents hash": hashes["contents_hash"],
						"Name hash": hashes["name_hash"],
						"Size hash": hashes["size_hash"]
					},
					"type": "dir",
					"dir contents": hashes["contents"]
				}]
				banner_printer(f"Baseline created for {str(d)}")
			json.dump(my_list, json_file, indent = 4)
			return True

def hashing(d: Path):
	if d.is_file():
		master_hash = hashlib.sha256()
		d_name = d.name
		d_info = d.stat()
		d_size_bytes = d_info.st_size.to_bytes(8, byteorder='big')
		file_hash = hashlib.sha256()
		with open(str(d), "rb") as my_file:
			for byte_block in iter(lambda: my_file.read(8192), b""):
				file_hash.update(byte_block)
		master_hash.update(file_hash.digest())
		name_hash = hashlib.sha256()
		name_hash.update(d_name.encode("utf-8"))
		name_hash = name_hash.hexdigest()
		size_hash = hashlib.sha256()
		size_hash.update(d_size_bytes)
		size_hash = size_hash.hexdigest()
		return {"contents_hash": master_hash.hexdigest(), "name_hash": name_hash, "size_hash": size_hash}
	elif d.is_dir():
		master_hash = hashlib.sha256()
		contents = []
		d_name = d.name
		name_hash = hashlib.sha256()
		name_hash.update(d_name.encode("utf-8"))
		name_hash = name_hash.hexdigest()
		d_size = d.stat().st_size.to_bytes(8, byteorder='big')
		size_hash = hashlib.sha256()
		size_hash.update(d_size)
		size_hash = size_hash.hexdigest()
		all_files = sorted([f for f in d.rglob("*") if f.is_file()])
		for f in all_files:
			relative_path = f.relative_to(d)
			f_name_hash = hashlib.sha256()
			f_name_hash.update(str(relative_path).encode("utf-8"))
			f_name_hash = f_name_hash.hexdigest()
			f_bytes = f.stat().st_size.to_bytes(8, byteorder='big')
			f_bytes_hash = hashlib.sha256()
			f_bytes_hash.update(f_bytes)
			f_bytes_hash = f_bytes_hash.hexdigest()
			file_hash = hashlib.sha256()
			master_f_hash = hashlib.sha256()
			with open(str(f), "rb") as my_file:
				for byte_block in iter(lambda: my_file.read(8192), b""):
					file_hash.update(byte_block)
			master_f_hash.update(file_hash.digest())
			master_f_hash = master_f_hash.hexdigest()
			contents.append({"name": str(relative_path), "contents_hash": master_f_hash, "name_hash": f_name_hash, "size_hash": f_bytes_hash})
			master_hash.update(str(relative_path).encode("utf-8"))
			master_hash.update(file_hash.digest())
		return {
			"contents_hash": master_hash.hexdigest(),
			"name_hash": name_hash,
			"size_hash": size_hash,
			"contents": [] if len(contents) == 0 else contents
		}

def checking(d: Path):
	try:
		with open("baselines.json", "r") as json_file:
			baselines = json.load(json_file)
			hashes =  hashing(d)
			t = 0
			check_info = dict()
			for baseline in baselines:
				if baseline["path"] == str(d):
					t = 1
					main_hash = baseline["hash"]
					if d.is_file():
						new_hash = dict()
						for key in hashes:
							if key != "contents":
								splitted_key = key.split("_")
								new_hash[f"{splitted_key[0].capitalize()} {splitted_key[1]}"] = hashes[key]
						for key in main_hash:
							if main_hash[key] != new_hash.get(key):
								check_info[key] = False
					elif d.is_dir():
						contents = baseline["dir contents"]
						old_hash = dict()
						new_hash = dict()
						for key in hashes:
							if key != "contents":
								splitted_key = key.split("_")
								new_hash[f"{splitted_key[0].capitalize()} {splitted_key[1]}"] = hashes[key]
						for key in main_hash:
							if main_hash[key] != new_hash.get(key):
								check_info[key] = False
						new_hash = dict()
						hashes = hashes["contents"]
						for obj in contents:
							old_hash[obj["name"]] = obj
						for obj in hashes:
							new_hash[obj["name"]] = obj
						deleted = old_hash.keys() - new_hash.keys()
						added = new_hash.keys() - old_hash.keys()
						if deleted:
							check_info["deleted"] = []
							for obj in deleted:
								check_info["deleted"].append(obj)
						if added:
							check_info["added"] = []
							for obj in added:
								check_info["added"].append(obj)
						check_info["dir contents"] = []
						for key1 in old_hash:
							a = dict()
							b = 0
							if new_hash.get(key1):
								for key2 in old_hash[key1]:
									if old_hash[key1][key2] != new_hash[key1][key2]:
										b = 1
										a[key2] = False
							if b == 1:
								a["name"] = key1
							if a:
								check_info["dir contents"].append(a)
			if t == 0:
				sys.exit(f"{str(d)} does not have a baseline!!")
			return check_info
	except FileNotFoundError:
		sys.exit("There are no baselines to check with!!")

def show_baseline(d: Path):
	try:
		with open("baselines.json", "r") as json_file:
			baselines = json.load(json_file)
			for baseline in baselines:
				if baseline["path"] == str(d):
					return baseline
		sys.exit(f"{str(d)} does not have a baseline!!")
	except FileNotFoundError:
		sys.exit("There are no baselines to show")

def check_report(check_info: dict, d: Path):
	if False in check_info.values():
		banner_printer("Noticed a change!!!")
		if d.is_file():
			for key in check_info:
				if not check_info[key]:
					banner_printer(f"The {key.split()[0]} of the {str(d)} has been changed!!", count = 1)
		elif d.is_dir():
			for key in check_info:
				if not check_info[key]:
					banner_printer(f"The {key.split()[0]} of the {str(d)} has been changed!!", count = 1)
			dir_contents = check_info["dir contents"]
			for i in range(0, len(dir_contents)):
				for key in dir_contents[i]:
					if not dir_contents[i][key]:
						splitted_key = key.split("_")
						rel_name = dir_contents[i]["name"]
						banner_printer(f"The {splitted_key[0].capitalize()} of the {str(d)}/{rel_name} has been changed!!", count = 1)
			for key in check_info:
				if key == "deleted" or key == "added":
					for obj in check_info[key]:
						banner_printer(f"The {str(d)}/{obj} has been {key.capitalize()}!!!", count = 1)
	else:
		banner_printer("No changes were noticed")

def banner_printer(msg, count = 2):
	if count == 2:
		print(len(msg) * "-")
		print(msg)
		print(len(msg) * "-")
	elif count == 1:
		print(msg)
		print(len(msg) * "-")
	
def main():
	parser = ArgumentParser(
		prog = "File Integrity Monitor",
		description = "Pure Python command-line FIM"
	)
	parser.add_argument(
		"path", help = "Input the directory/file path you want to --check or --baseline", type = str
	)
	group = parser.add_mutually_exclusive_group(required = True)
	group.add_argument(
		"--baseline", help = "Create or update a baseline", action = "store_true"
	)
	group.add_argument(
		"--check", help = "Scans and compares against the baseline", action = "store_true"
	)
	group.add_argument(
		"--show", help = "Shows the stored baseline of the provided path", action = "store_true"
	)
	args = parser.parse_args()
	args.path = dir_check(args.path)
	if args.baseline:
		baseline_storage(args.path)
	elif args.check:
		check = checking(args.path)
		check_report(check, args.path)
	elif args.show:
		print(show_baseline(args.path))

if __name__ == "__main__":
	main()
