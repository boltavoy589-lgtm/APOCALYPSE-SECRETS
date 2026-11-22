import cv2,numpy as np
def gc(img,r,out,light=False,pad=6):
    x0,y0,x1,y1=r; sub=img[y0:y1,x0:x1].copy(); h,w=sub.shape[:2]
    mask=np.zeros((h,w),np.uint8); mask[:]=cv2.GC_PR_BGD
    mask[pad:h-pad,pad:w-pad]=cv2.GC_PR_FGD
    mask[h//5:h*4//5,w//3:w*2//3]=cv2.GC_FGD
    mask[:3,:]=cv2.GC_BGD;mask[-3:,:]=cv2.GC_BGD;mask[:,:3]=cv2.GC_BGD;mask[:,-3:]=cv2.GC_BGD
    if light:
        bg=np.median(np.vstack([sub[:4].reshape(-1,3),sub[-4:].reshape(-1,3)]),axis=0)
        d=np.linalg.norm(sub.astype(float)-bg,axis=2); mask[(d<22)]=cv2.GC_BGD
    b=np.zeros((1,65));f=np.zeros((1,65))
    cv2.grabCut(sub,mask,None,b,f,6,cv2.GC_INIT_WITH_MASK)
    m=((mask==1)|(mask==3)).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(m)
    if n>1: k=1+np.argmax(st[1:,4]); m=(lab==k).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); m=cv2.erode(m,np.ones((2,2),np.uint8))
    a=cv2.GaussianBlur(m*255,(3,3),0)
    ys,xs=np.where(m>0); y0_,y1_,x0_,x1_=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    rgba=np.dstack([sub,a])[y0_:y1_,x0_:x1_]; cv2.imwrite('cut/'+out+'.png',rgba)
s2=cv2.imread('s2.png'); s6=cv2.imread('s6.jpg')
G={'g_front':(55,110,255,610),'g_side':(430,40,575,600),'g_back':(615,40,790,610),'g_34':(265,70,410,605),
 'p_stand':(40,615,150,975),'p_run':(190,640,445,950),'p_crouch':(440,700,650,965),'p_flash':(700,635,870,965),'p_fight':(880,635,1110,965)}
for k,r in G.items(): gc(s2,r,k)
Z=[(15,105,120,425),(138,105,238,425),(235,105,340,425),(335,190,425,425),(405,105,495,425),(480,150,565,425),(585,105,668,425),(668,105,762,425),(765,105,852,425),(850,105,935,425),(925,105,1042,425),(1045,105,1130,425)]
for i,r in enumerate(Z): gc(s6,r,f'z{i}',light=True)
import glob
fs=sorted(glob.glob('cut/*.png')); print(len(fs))
H=300; tiles=[]
for f in fs:
    im=cv2.imread(f,-1); s=H/im.shape[0]; im=cv2.resize(im,None,fx=s,fy=s); bg=np.full((H,im.shape[1],3),(90,60,90),np.uint8)
    a=im[...,3:4]/255.; tiles.append((im[...,:3]*a+bg*(1-a)).astype(np.uint8))
row=[];rows=[];w=0
for t in tiles:
    if w+t.shape[1]>1800: rows.append(np.hstack(row));row=[];w=0
    row.append(t);w+=t.shape[1]
rows.append(np.hstack(row)); W=max(r.shape[1] for r in rows)
cv2.imwrite('sheet.png',np.vstack([np.pad(r,((0,0),(0,W-r.shape[1]),(0,0))) for r in rows]))
