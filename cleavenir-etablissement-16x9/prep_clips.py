"""Floute le tableau en anglais du plan de classe (suivi linéaire)."""
import cv2,numpy as np,glob,sys
src,dst=sys.argv[1:3]
for f in sorted(glob.glob(src+'/*.jpg')):
    i=int(f[-8:-4]); im=cv2.imread(f); u=(i-10)/160; x=884-212*u; m=np.zeros(im.shape[:2],np.float32)
    cv2.rectangle(m,(int(x-14),86),(int(x+142),246),1,-1); m=cv2.GaussianBlur(m,(0,0),5)[...,None]
    cv2.imwrite(dst+f[-9:],(im*(1-m)+cv2.GaussianBlur(im,(0,0),13)*m).astype(np.uint8),[1,94])
