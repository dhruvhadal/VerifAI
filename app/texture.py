import cv2, numpy as np
def descriptor(im):
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('float32')
    y,x=np.ogrid[-64:64,-64:64]
    d=(x/51)**2+(y/57)**2
    zones=[d<.48,(d>=.48)&(d<1),(d>=1)&(d<1.6)]
    layers=[]
    for ch in [gray,*cv2.cvtColor(im,cv2.COLOR_BGR2YCrCb).astype('float32').transpose(2,0,1)[1:]]:
        for sigma in [.75,1.5,3.0]:
            layers.append(ch-cv2.GaussianBlur(ch,(0,0),sigma))
        layers.append(cv2.Laplacian(ch,cv2.CV_32F))
    desc=[]
    for v in layers:
        # Relative texture/edge energy suppresses some global sharpness differences.
        features=[]
        for mask in zones:
            a=v[mask]
            stats=[np.mean(abs(a)),np.std(a),np.mean(abs(a)>3),np.mean(abs(a)>8)]
            for shift in ((0,1),(1,0),(1,1)):
                stats.append(np.mean(abs(a-np.roll(v,shift,(0,1))[mask])))
            features.append(np.log(np.asarray(stats)+.05))
        desc.extend(features[0]-features[2])
        desc.extend(features[1]-features[2])
    return np.array(desc,dtype=np.float64)
def pool(images):
    if len(images)<3:return None
    data=np.stack([descriptor(im) for im in images])
    return np.concatenate((data.mean(0),data.std(0)))
