"""Mentions LinkedIn pour Buffer. Usage : python3 tools/mentions.py post.txt
Affiche le JSON "annotations" : la première apparition exacte de chaque nom de organismes.json (champ "nom") devient une mention."""
import json,sys,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T=open(sys.argv[1],encoding="utf-8").read().rstrip("\n"); u=lambda s:len(s.encode("utf-16-le"))//2; out=[]; pris=[]
for o in sorted(json.load(open(R+"/organismes.json",encoding="utf-8"))["linkedin"],key=lambda o:-len(o["nom"])):
    n=o["nom"]; i=-1
    while (i:=T.find(n,i+1))>=0:
        j=i+len(n)
        if any(a<j and i<b for a,b in pris) or (i and T[i-1].isalnum()) or (j<len(T) and T[j].isalnum()): continue
        if T[T.rfind("\n",0,i)+1:i].endswith("#") : continue
        pris.append((i,j)); out.append(dict(id=o["id"],link="https://www.linkedin.com/company/"+o["page"],entity="urn:li:organization:"+o["id"],vanityName=o["page"],localizedName=n,start=u(T[:i]),length=u(n))); break
print(json.dumps(sorted(out,key=lambda a:a["start"]),ensure_ascii=False))
