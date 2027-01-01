"""Server-owned typed official route operations, not a raw frame API."""
from dataclasses import dataclass
import math
from . import protocol,row_fixture
from .name_edits import NameEdit
from . import official33_controls as c,official33_scope

INSERT = dict(zip(c.NODES,(41,20,25,7,10,11,16,13,12,8,9,23,40,46)))
TARGETS = {94:5,102:0,110:3}


def owner(state,eid):
    found=[i for i,w in enumerate(state['modifiers']) if w[8:10]==[eid,TARGETS[eid]]]
    if len(found)>1:raise ValueError('Duplicate controller target')
    return found[0] if found else None


def default_modifier(eid):
    if type(eid) is not int or eid not in TARGETS:raise ValueError('Unmeasured controller target')
    return [0,0,65534,0,32767,65534,32767,66,eid,TARGETS[eid],
            0,0,0,32767,32767,66,0,0,0,0,0,65534,65534,0,0]


def curve(words,eid):
    expected=default_modifier(eid)
    return (type(words) is list and len(words)==25 and words[0] in (0,12,13)
            and words[10] in ((0,6) if eid==94 else (0,))
            and words[17] in ((0,1) if eid==94 else (0,))
            and all(words[i]==expected[i] for i in range(25) if i not in (0,10,17)))


@dataclass(frozen=True)
class Operation:
    kind:str
    eid:int=0
    pid:int=0
    value:float=0
    text:str=''

    def frame(self,state):
        if (type(self.kind) is not str or type(self.eid) is not int
                or type(self.pid) is not int or type(self.text) is not str):
            raise ValueError('Typed operation fields required')
        if self.kind=='bypass':
            if type(self.value) is not bool:raise ValueError('Explicit boolean bypass required')
        elif type(self.value) not in (int,float) or not math.isfinite(self.value):
            raise ValueError('Finite typed operation value required')
        if self.kind not in ('name',) and self.text:raise ValueError('Unexpected operation text')
        eid,pid,value=self.eid,self.pid,self.value
        if self.kind=='param':
            from . import firmware_policy,firmware_identity
            if (state.get('firmware')==firmware_identity.RELEASE3302_KEY
                    and not firmware_policy.numeric_allowed(state['firmware'],state.get('variant'),eid,pid)):
                raise ValueError('This changed or unknown scalar needs delta qualification')
            return c.control(eid,pid).frame(value)
        if self.kind in ('drive_model','drive_param'):
            from . import official33_drive
            if eid!=118 or (self.kind=='drive_model' and pid):raise ValueError('Only typed Drive1 model/voicing')
            op=official33_drive.Model(value) if self.kind=='drive_model' else official33_drive.Scalar(pid,value)
            return op.frame(state)
        if self.kind=='amp_detail':
            if eid!=58:raise ValueError('Only measured Amp1 details')
            from . import official33_amp_details
            return official33_amp_details.checked(state,pid,value).frame(value)
        if self.kind=='model':
            if pid:raise ValueError('Model parameter comes from the host reference')
            return c.model_frame(eid,value)
        if self.kind=='bypass':
            if pid:raise ValueError('Bypass parameter comes from the host reference')
            return c.bypass_frame(eid,value)
        if self.kind=='cab':
            if eid!=62:raise ValueError('Only Cab1')
            return c.cab_frame(pid,value)
        if self.kind=='dynacab':
            from . import dynacab_build
            if eid!=62:raise ValueError('Only Cab1/A Dyna-Cab')
            return dynacab_build.checked(state,pid,value).frame()
        if self.kind=='channel':
            if pid or (eid in (37,42) and value!=0):raise ValueError('Input/Output stay on A')
            return c.channel_frame(eid,value)
        if self.kind=='scene':
            if eid or pid:raise ValueError('Unexpected scene address')
            return c.scene_frame(value)
        if self.kind=='tempo':
            if pid or value:raise ValueError('Only explicit Tempo NONE')
            return c.tempo_frame(eid)
        if self.kind in ('select','insert','edge'):
            if pid or value or eid not in c.NODES:raise ValueError('Only the exact measured first row')
            col=c.NODES.index(eid)
            if self.kind=='select':return row_fixture.select(1,col+1)
            if self.kind=='insert':return protocol.envelope(1,[50,0,eid,0,0,0,INSERT[eid],0,0,0,0,0,0,0,0])
            if col==0:raise ValueError('No incoming edge to Input')
            return row_fixture.connect(1,col)
        if self.kind=='name':
            if eid or value or type(pid) is not int or pid not in range(9):raise ValueError('Preset or scene1-8 name required')
            return NameEdit(state['preset'][0],self.text,pid or None).frame()
        if self.kind in ('allocate','source','auto','scope'):
            if not official33_scope.controllers(state.get('firmware'),state.get('variant')):
                raise ValueError('Controller writes are not qualified on this firmware')
            if eid not in TARGETS or pid:raise ValueError('Unmeasured controller operation')
            index=owner(state,eid)
            if self.kind=='allocate':
                if value or index is not None or not any(w[0]==w[8]==0 for w in state['modifiers']):
                    raise ValueError('Allocate only a genuinely unassigned target/slot')
                return protocol.envelope(1,[58,0,eid,0,TARGETS[eid],0]+[0]*9)
            if index is None or not curve(state['modifiers'][index],eid):
                raise ValueError('Fresh complete measured controller curve required')
            if self.kind=='source' and type(value) is int and value in (12,13):
                return protocol.param_frame(index+3,0,value,opcode=9)
            if self.kind=='auto' and type(value) is int and value in ((0,6) if eid==94 else (0,)):
                return protocol.param_frame(index+3,10,value,opcode=9)
            if self.kind=='scope' and eid==94 and type(value) is int and value in (0,1):
                return protocol.param_frame(index+3,17,value,opcode=9)
        raise ValueError('Operation outside the measured official grammar')
