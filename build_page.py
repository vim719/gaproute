import sys
tpl, data, out = sys.argv[1:4]
t = open(tpl).read()
d = open(data).read().replace('</', '<\\/')
assert '/*DATA*/' in t
open(out, 'w').write(t.replace('/*DATA*/', d))
