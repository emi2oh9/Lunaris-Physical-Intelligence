import sys
from learning.restrict import launch

for key in sys.argv[1:]:
    launch('train','smoke' if key=='smoke' else 'fit',key)
    launch('validation','evaluate',key)
