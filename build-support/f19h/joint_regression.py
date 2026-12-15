"""New targeted source-level regression; no MWM read or prior PASS retest.
Compile exact product method bodies using minimal geometry and Segment doubles.
Attributes and joint IDs for the E62 fixtures are read from the archived 261101 f05f.tsv.
"""
from pathlib import Path
import sys, re, subprocess, tempfile, csv, zipfile, collections, json
before,after,header,fixture,output=map(Path,sys.argv[1:6])
old=before.read_text(); new=after.read_text()
out=output;out.mkdir(parents=True,exist_ok=True)
def method(src, name):
    start=src.index(name); begin=src.index('{',start); depth=1; end=begin+1
    while depth:
        depth+=(src[end]=='{')-(src[end]=='}');end+=1
    return src[start:end]
def guard(src, flag):
    begin=src.index('    // A joint may contain more than')
    finish=src.index('    RouteWeight summaryWeight;',begin)
    return src[begin:finish].replace(f'if ({flag}) continue;',f'return !{flag};')
helper=method(old,'bool IndexGraph::Cb6SuitableForOptions')
assert helper==method(new,'bool IndexGraph::Cb6SuitableForOptions')
f05=zipfile.ZipFile(fixture); maps=json.loads(f05.read('maps.json'))
assert maps['Japan_Hokkaido Region_Sapporo']['version']==261101
features={};segments=[]
for line in f05.read('f05f.tsv').decode().splitlines():
    c=line.split('\t')
    if c[0]=='F':features[int(c[1])]=c[2].split('|')
    else:
        assert c[0]=='S'
        segments.append(list(map(int,c[1:])))
roads={}
for f,s,oneway,j1,j2 in segments:
    tags=features[f]
    assert 'hwtag-toll' in tags and any(x.startswith('highway-motorway') for x in tags)
    roads[f]=(max(s+2,roads.get(f,(0,0))[0]),oneway)
assert len(roads)==5
fixture_rows='\n'.join(f'{{{f},{s},{d},{j1},{j2}}},' for f,s,o,j1,j2 in segments for d in ([1] if o else [0,1]))
fixture_roads='\n'.join(f'g.roads[{f}] = {{{n}, {str(bool(o)).lower()}, 6, true}};' for f,(n,o) in roads.items())
prefix=r'''
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <map>
#include <vector>
#include <string>
#include <stdexcept>
#include "cb6_f10_fare.hpp"
namespace routing {
using NumMwmId=uint32_t;
struct RoutingOptions {
 enum Option {Toll=2, Motorway=4,Ferry=8};
 unsigned mask=0;
 bool Has(Option o) const{return (mask&o)!=0;}
 void Remove(Option o){mask &= ~unsigned(o);}
 unsigned GetOptions()const{return mask;}
};
struct Segment {
 unsigned mwm,f,s; bool d;
 Segment(unsigned m,unsigned feat,unsigned idx,bool dir):mwm(m),f(feat),s(idx),d(dir){}
 unsigned GetFeatureId() const{return f;} unsigned GetSegmentIdx()const{return s;}
 bool IsForward()const{return d;} bool IsRealSegment()const{return true;}
 unsigned GetPointId(bool front)const{return d==front?s+1:s;}
 void Next(bool forward){forward?++s:--s;}
 bool operator==(Segment const& other)const{return f==other.f&&s==other.s&&d==other.d&&mwm==other.mwm;}
};
struct RoadPoint {unsigned f,p; unsigned GetFeatureId()const{return f;} unsigned GetPointId()const{return p;}};
struct RoadGeometry {
 unsigned points;bool oneWay;unsigned type;bool valid;
 bool IsValid()const{return valid;} bool IsOneWay()const{return oneWay;}
 unsigned GetPointsCount()const{return points;}
 RoutingOptions GetRoutingOptions()const{return {type};}
 bool SuitableForOptions(RoutingOptions avoid)const{return (avoid.GetOptions()&type)==0;}
};
using SegmentListT=std::vector<Segment>;
struct IndexGraph {
 std::map<unsigned,RoadGeometry> roads;
 RoutingOptions m_avoidRoutingOptions{2};
 bool m_cb6OfficialFreeEnabled=true;
 std::string m_cb6FareRegion="Japan_Hokkaido Region_Sapporo";
 RoadGeometry const &GetRoadGeometry(unsigned f)const{return roads.at(f);}
 bool Cb6SuitableForOptions(Segment const &)const;
 void Before(RoadPoint const &,NumMwmId,bool,SegmentListT &)const;
 void After(RoadPoint const &,NumMwmId,bool,SegmentListT &)const;
 bool GuardBefore(Segment const &,unsigned,unsigned)const;
 bool GuardAfter(Segment const &,unsigned,unsigned)const;
};
'''
def candidate(src, tag):return method(src,'void IndexGraph::GetSegmentCandidateForRoadPoint').replace('IndexGraph::GetSegmentCandidateForRoadPoint',f'IndexGraph::{tag}')
def gmethod(src,tag,flag):
    return f'bool IndexGraph::Guard{tag}(Segment const & firstChild,unsigned currentPointId,unsigned lastPointId)const {{\n auto increment=[=](uint32_t p){{return currentPointId<lastPointId?p+1:p-1;}};\n'+guard(src,flag)+'}\n'
main=r'''
}
using namespace routing;
void check(bool b,char const *msg){if(!b)throw std::runtime_error(msg);}
bool has(SegmentListT const& c,Segment const& a){return std::find(c.begin(),c.end(),a)!=c.end();}
int main(){
 IndexGraph g;
 ROADS_PLACEHOLDER
 struct Row {unsigned f,s;bool d;int j1,j2;}; Row rows[]={
 ROWS_PLACEHOLDER
 };
 std::cout<<"feature,segment,forward,roadpoint_joint_before,roadpoint_joint_after,old_outgoing,new_outgoing,old_ingoing,new_ingoing\n";
 unsigned count=0;
 for(auto r:rows) {
   Segment a(1,r.f,r.s,r.d);
   check(g.Cb6SuitableForOptions(a),"known E62 certified free denied by segment helper");
   SegmentListT bo,ao,bi,ai;
   RoadPoint start{r.f,a.GetPointId(false)},finish{r.f,a.GetPointId(true)};
   g.Before(start,1,true,bo); g.After(start,1,true,ao);
   g.Before(finish,1,false,bi);g.After(finish,1,false,ai);
   check(!has(bo,a)&&has(ao,a)&&!has(bi,a)&&has(ai,a),"Joint candidate regression");
   std::cout<<r.f<<','<<r.s<<','<<r.d<<','<<r.j1<<','<<r.j2<<','<<has(bo,a)<<','<<has(ao,a)<<','<<has(bi,a)<<','<<has(ai,a)<<'\n';
   ++count;
 }
 check(count==36,"named direction coverage");
 // Actual archived common joint ID 950: 3752 seg6 ends and 3749 seg0 begins.
 // Two directions at this junction; never infer other junctions.
 SegmentListT old950,new950,oldReverse,newReverse;
 for(auto rp:{RoadPoint{3752,7},RoadPoint{3749,0}}){
   g.Before(rp,1,true,old950);g.After(rp,1,true,new950);
   g.Before(rp,1,false,oldReverse);g.After(rp,1,false,newReverse);
 }
 check(old950.empty()&&oldReverse.empty(),"old joint 950 exclusion");
 check(has(new950,{1,3749,0,true})&&has(new950,{1,3752,6,false}),"joint 950 outgoing");
 check(has(newReverse,{1,3752,6,true})&&has(newReverse,{1,3749,0,false}),"joint 950 incoming");
 check(g.GuardAfter({1,3752,0,true},0,7),"all free forward joint");
 check(g.GuardAfter({1,3752,6,false},7,0),"all free reverse joint");
 check(g.GuardAfter({1,3752,6,true},7,0),"ingoing traversal preserves segment travel direction");
 // New negative cases: same actual road fixture but disabled exception or motorway avoidance.
 g.m_cb6OfficialFreeEnabled=false;
 SegmentListT off;g.After({3749,0},1,true,off);check(off.empty(),"disabled free exception");
 g.m_cb6OfficialFreeEnabled=true;g.m_avoidRoutingOptions={6};
 SegmentListT avoid;g.After({3749,0},1,true,avoid);check(avoid.empty(),"motorway avoidance");
 g.m_avoidRoutingOptions={2};
 // Synthetic road geometry using existing direction keys: unknown interior must not leak.
 g.m_cb6FareRegion=std::string(cb6::kF10Free[0].region);
 g.roads[1154]={3,false,6,true};
 check(g.GuardBefore({1,1154,0,true},0,2)&&!g.GuardAfter({1,1154,0,true},0,2),"unknown tolled interior rejection");
 auto paid=cb6::kF10Paid[0];
 g.m_cb6FareRegion=std::string(paid.region);
 g.roads[paid.feature]={paid.segment+2,false,0,true};
 SegmentListT denied; Segment a{1,paid.feature,paid.segment,paid.forward};
 g.After({paid.feature,a.GetPointId(false)},1,true,denied);
 check(!has(denied,a),"official paid on standard non-toll");
 check(!g.GuardAfter(a,a.GetPointId(false),a.GetPointId(true)),"official paid guard");
 std::cerr<<"PASS: 36 actual attributed directional keys, joint 950 incoming/outgoing, new policy guards. Source-body harness only; not a device route test.\n";
}
'''
source=prefix+helper+'\n'+candidate(old,'Before')+'\n'+candidate(new,'After')+'\n'+gmethod(old,'Before','cb6PaidJoint')+gmethod(new,'After','cb6RejectedJoint')+main.replace('ROADS_PLACEHOLDER',fixture_roads).replace('ROWS_PLACEHOLDER',fixture_rows)
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'regression.cpp';path.write_text(source)
    binary=Path(td)/'regression'
    subprocess.run(['g++','-std=c++20','-O2','-I',str(header.parent.resolve()),str(path),'-o',str(binary)],check=True)
    result=subprocess.run([str(binary)],capture_output=True,text=True)
    (out/'F19H_joint_regression.csv').write_text(result.stdout)
    (out/'F19H_joint_regression.txt').write_text(result.stderr)
    print(result.stderr,end='')
    result.check_returncode()
