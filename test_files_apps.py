"""
test_files_apps.py - tries every function of files_apps.py and prints the result.
Run:  python3 test_files_apps.py
Everything it creates is deleted at the end.
"""
import time

import files_apps as fa


def show(label, result):
    print(f"{label:34} -> {result}")


print("Workspace:", fa.WORKSPACE, "\n")

print("--- files and folders ---")
show("list_files()", fa.list_files())
show("create_file('uvs_test.txt')", fa.create_file("uvs_test.txt"))
show("create_file('uvs_test.txt') again", fa.create_file("uvs_test.txt"))
show("create_folder('uvs_folder')", fa.create_folder("uvs_folder"))
show("rename_file('uvs_test.txt', ...)", fa.rename_file("uvs_test.txt", "uvs_renamed.txt"))
show("list_files()", fa.list_files())
show("delete_file('uvs_folder')", fa.delete_file("uvs_folder"))
show("delete_file('uvs_renamed.txt')", fa.delete_file("uvs_renamed.txt"))
show("delete_file('uvs_renamed.txt') again", fa.delete_file("uvs_renamed.txt"))
show("create_file('uvs_c.txt')", fa.create_file("uvs_c.txt"))
show("rename_file('uvs_c', 'uvs_d')", fa.rename_file("uvs_c", "uvs_d"))
show("list_files()", fa.list_files())
show("delete_file('uvs_d.txt')", fa.delete_file("uvs_d.txt"))

print("\n--- unsafe names (all must be refused) ---")
show("create_file('../hack.txt')", fa.create_file("../hack.txt"))
show("delete_file('/etc/passwd')", fa.delete_file("/etc/passwd"))
show("create_file('..')", fa.create_file(".."))
show("rename_file('a', '../b')", fa.rename_file("a", "../b"))

print("\n--- applications ---")
show("open_app('rm -rf /')", fa.open_app("rm -rf /"))
show("close_app('terminal')", fa.close_app("terminal"))
show("open_app('calculator')", fa.open_app("calculator"))
time.sleep(3)
show("close_app('calculator')", fa.close_app("calculator"))
show("close_app('calculator') again", fa.close_app("calculator"))

print("\n--- open a file in the text editor ---")
show("create_file('uvs_open.txt')", fa.create_file("uvs_open.txt"))
show("open_file('uvs_open')", fa.open_file("uvs_open"))
time.sleep(3)
show("close_app('text editor')", fa.close_app("text editor"))
show("open_file('nothing_here')", fa.open_file("nothing_here"))
show("open_file('uvs_folder')", fa.open_file("uvs_folder"))
show("open_file('../etc/passwd')", fa.open_file("../etc/passwd"))

print("\n--- cleanup ---")
fa.delete_file("uvs_open.txt")
fa.delete_file("uvs_test.txt")
fa.delete_file("uvs_renamed.txt")
import os
if os.path.isdir(os.path.join(fa.WORKSPACE, "uvs_folder")):
    os.rmdir(os.path.join(fa.WORKSPACE, "uvs_folder"))
show("list_files()", fa.list_files())
