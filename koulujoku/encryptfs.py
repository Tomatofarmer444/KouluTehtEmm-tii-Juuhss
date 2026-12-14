import crypting
import os
assert os.path.exists("fs.txt"), "File fs.txt does not exist. Please create it before running the script."
with open("fs.txt", "rb") as f:
    plain = f.read()

key = crypting.new_key()
with open("fs.txt", "wb") as f:
    f.write(key + b"|" + crypting.encrypt(plain, key))