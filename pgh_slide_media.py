"""Bounded, authenticated upload validation for public promotional H.264 MP4 slides."""
import struct, hashlib, re
MAX_VIDEO=20*1024*1024
MAX_TOTAL=60*1024*1024
VIDEO_NAME=re.compile(r'[a-f0-9]{32}\.mp4')
VIDEO_URL=re.compile(r'/uploaded_media/[a-f0-9]{32}\.mp4')
def boxes(data,start,end):
    count=0
    while start<end:
        if end-start<8:raise ValueError('Truncated MP4 box')
        size,kind=struct.unpack_from('>I4s',data,start);header=8
        if size==1:
            if end-start<16:raise ValueError('Truncated extended MP4 box')
            size=struct.unpack_from('>Q',data,start+8)[0];header=16
        elif size==0:size=end-start
        if size<header or start+size>end:raise ValueError('Invalid MP4 box length')
        count+=1
        if count>10000:raise ValueError('Too many MP4 boxes')
        yield kind,start+header,start+size
        start+=size
def children(data,b,kind):
    return [x for x in boxes(data,b[1],b[2]) if x[0]==kind]
def one(data,b,kind):
    found=children(data,b,kind)
    if len(found)!=1:raise ValueError('Invalid MP4 structure')
    return found[0]
def validate_video(data):
    if not 32<=len(data)<=MAX_VIDEO:raise ValueError('MP4 must be at most 20 MB')
    top=list(boxes(data,0,len(data)))
    if not top or top[0][0]!=b'ftyp' or len([x for x in top if x[0]==b'moov'])!=1 or not any(x[0]==b'mdat' and x[2]>x[1] for x in top):raise ValueError('Invalid MP4 container')
    moov=next(x for x in top if x[0]==b'moov')
    mv=one(data,moov,b'mvhd');p=mv[1]
    if mv[2]-p<20:raise ValueError('Truncated MP4 duration')
    if data[p]==0:timescale,duration=struct.unpack_from('>II',data,p+12)
    elif data[p]==1 and mv[2]-p>=32:timescale,duration=struct.unpack_from('>IQ',data,p+20)
    else:raise ValueError('Invalid MP4 duration')
    if not timescale or not 0<duration/timescale<=60:raise ValueError('Video must be 1–60 seconds')
    video=[]
    for track in children(data,moov,b'trak'):
        mdia=one(data,track,b'mdia');hdlr=one(data,mdia,b'hdlr')
        if hdlr[2]-hdlr[1]<12:raise ValueError('Invalid MP4 track')
        if data[hdlr[1]+8:hdlr[1]+12]!=b'vide':continue
        stsd=one(data,one(data,one(data,mdia,b'minf'),b'stbl'),b'stsd')
        if stsd[2]-stsd[1]<8:raise ValueError('Invalid video sample description')
        entries=list(boxes(data,stsd[1]+8,stsd[2]))
        if len(entries)!=1 or entries[0][0] not in (b'avc1',b'avc3'):raise ValueError('Use H.264 MP4 (AVC), not HEVC/other codecs')
        _,a,b=entries[0]
        if b-a<78:raise ValueError('Invalid H.264 sample entry')
        w,h=struct.unpack_from('>HH',data,a+24)
        if not 16<=w<=3840 or not 16<=h<=2160:raise ValueError('Video dimensions exceed 3840×2160')
        video.append((w,h))
    if len(video)!=1:raise ValueError('One H.264 video track required')
    return {'width':video[0][0],'height':video[0][1],'duration':round(duration/timescale,3)}
def video_name(data):return hashlib.sha256(data).hexdigest()[:32]+'.mp4'
