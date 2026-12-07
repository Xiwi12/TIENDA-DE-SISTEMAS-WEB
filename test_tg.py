import urllib.request, urllib.parse
params = urllib.parse.urlencode({"chat_id": "1173922455", "text": "Hola desde Python"})
res = urllib.request.urlopen(f"https://telegram.org?{params}").read()
print(res.decode())
