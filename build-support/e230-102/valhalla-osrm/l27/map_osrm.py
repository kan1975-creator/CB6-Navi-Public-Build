import argparse,csv,struct,tarfile
from pathlib import Path

def map_ids(archive, evidence, output):
    with tarfile.open(archive) as t:
        base='/common/nbn_data/osm_node_ids/'
        packed=t.extractfile(base+'packed').read()
        count=struct.unpack('<Q',t.extractfile(base+'number_of_elements.meta').read())[0]
    if len(packed)*8<count*34: raise ValueError('truncated packed IDs')
    def osm(i):
        i=int(i)
        if not 0<=i<count: raise ValueError(f'node index out of range: {i}')
        bit=i*34; start=bit//8
        return (int.from_bytes(packed[start:start+6],'little')>>(bit%8))&((1<<34)-1)
    with open(evidence,newline='') as src,open(output,'w',newline='') as dst:
        w=csv.writer(dst);w.writerow(['osm_node','edge_a','edge_b','merge','osm_shape_a','osm_shape_b'])
        for node,a,b,merge,sa,sb in csv.reader(src):
            if merge not in ('0','1'): raise ValueError('invalid merge flag')
            w.writerow([osm(node),int(a),int(b),merge,*[';'.join(str(osm(n)) for n in shape.split(';')) for shape in (sa,sb)]])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('evidence');p.add_argument('output');a=p.parse_args();map_ids(a.archive,a.evidence,a.output)
