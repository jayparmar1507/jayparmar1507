"""which pictures are rendered; those between are made from their neighbours"""
import os,sys; G= __import__('os').environ['FILM']+'/'
L=sorted(set(list(range(0,174,6))+list(range(174,216,2))+list(range(216,264))+list(range(264,304,2))+list(range(304,404))+list(range(404,472,2))+list(range(472,520))+list(range(520,653,2))+list(range(653,792,6))+[796]))
gaps=[(a,b) for a,b in zip(L[:-1],L[1:]) if b-a>1]
done=lambda d,f:os.path.exists(G+f'{d}/z{f:04d}.exr') and os.path.exists(G+f'{d}/i{f:04d}.exr')
if __name__=='__main__':
    d=sys.argv[1]; todo=[f for f in L if not done(d,f)]
    if len(sys.argv)>2: first=[f for f in (388,454,420,516,480,230,300,340,640,0) if f in todo]; todo=first+[f for f in todo if f not in first]; [open(G+'list%d'%k,'w').write(','.join(map(str,todo[k::2]))) for k in (0,1)]; print(len(todo))
    else: h=[f for f in L if 384<f<653]; print(f'{len(L)-len(todo)} of {len(L)}; hero part {sum(done(d,f) for f in h)} of {len(h)}')
