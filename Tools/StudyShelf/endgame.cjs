// Generate the in-game chess guide. Run with Node.js and sharp.
const sharp = require("sharp");
const path = require("node:path");
const out = process.argv[2] || path.join(__dirname, "../../ArtSource/EndgameMagazine/Page14.png");
const ink = "#0d2323", red = "#ab311e", cream = "#fff0cf";
const cut = "none";
const circle = (x,y,r,c) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
const line = (d,c=ink,w=4,f=cut) => `<path d="${d}" fill="${f}" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`;
const solid = (d,c=ink) => `<path d="${d}" fill="${c}"/>`;
const box = (x,y,w,h,c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`;
// Draw each silhouette in the same 100-unit space for both the key and the diagrams.
const pieces = {
    King: line("M50 4V23 M43 11H57",ink,5)
        +line("M50 20 C43 20 39 27 40 34 C21 19 0 44 12 58 L22 69 Q26 79 20 92 Q50 102 80 92 Q74 79 78 69 L88 58 C100 44 79 19 60 34 C61 27 57 20 50 20Z",ink,3,ink)
        +line("M48 66 Q34 65 23 68 L15 59 C5 45 17 29 31 35 Q48 42 48 66Z M52 66 Q66 65 77 68 L85 59 C95 45 83 29 69 35 Q52 42 52 66Z M50 41 Q41 26 50 25 Q59 26 50 41Z",cream,3.5)
        +line("M26 76 Q50 72 74 76 M25 85 Q50 81 75 85",cream,4),
    Queen: solid("M5 20 L26 57 27 10 42 52 50 7 58 52 73 10 74 57 95 20 87 64 Q76 78 85 93 Q50 102 15 93 Q24 78 13 64Z")
        +[[5,18],[27,10],[50,7],[73,10],[95,18]].map(([x,y])=>circle(x,y,6.5,ink)).join("")
        +line("M22 69 Q50 63 78 69 M24 78 Q50 73 76 78 M23 87 Q50 82 77 87",cream,4),
    Rook: solid("M13 6H29V16H42V6H58V16H71V6H87V28L74 40V67L84 78V87H93V98H7V87H16V78L26 67V40L13 28Z")
        +line("M20 27H80 M32 39H68 M32 67H68 M23 79H77 M16 88H84",cream,4),
    Bishop: circle(50,9,8,ink)+solid("M50 14 C39 22 8 35 32 62 L26 79 Q50 86 74 79 L68 62 C92 35 61 22 50 14Z M49 75 C43 97 26 79 1 89 L6 100 C20 94 42 105 50 92 C58 105 80 94 94 100 L99 89 C74 79 57 97 51 75Z")
        +line("M50 31V50 M41 40H59 M39 62Q50 60 61 62 M35 73Q50 70 65 73",cream,4),
    Knight: solid("M12 94 L16 84 24 84 Q28 66 49 49 L42 48 26 60 Q17 66 9 53 L6 47 28 17 26 3 40 13 52 3 52 13 Q89 18 90 84 L94 94Z")
        +line("M27 85H82 M54 21Q78 28 80 74 M33 28L38 27 M16 48L17 46 M26 57Q46 46 52 36",cream,4),
    Pawn: circle(50,17,12,ink)+circle(50,41,21,ink)+solid("M15 96 Q11 66 41 52H59 Q89 66 85 96Z")
};
function glyph(name,cx,cy,size) {
    return `<g transform="translate(${cx-size/2} ${cy-size/2}) scale(${size/100})">${pieces[name]}</g>`;
}
function mark(x,y,move,capture) {
    const ring = capture ? `<circle cx="${x}" cy="${y}" r="9.6" fill="none" stroke="#101010" stroke-width="3.6"/>` : "";
    return ring + (move ? circle(x,y,5.5,"#cc2918") : "");
}
function diagram(name,x,y) {
    const step=31;
    let result=box(x-1,y-1,157,157,ink);
    for(let i=-2;i<=2;i++) for(let j=-2;j<=2;j++){
        const cx=x+(i+2.5)*step,cy=y+(j+2.5)*step;
        result+=box(cx-step/2,cy-step/2,step+.15,step+.15,(i+j)%2?"#9eae94":"#fff4da");
        if(!i&&!j){result+=glyph(name,cx,cy,26);continue;}
        const axis=!i||!j,diag=Math.abs(i)===Math.abs(j);
        const to={King:Math.max(Math.abs(i),Math.abs(j))===1,Queen:axis||diag,Rook:axis,
            Bishop:diag,Knight:Math.abs(i*j)===2,Pawn:j===-1&&Math.abs(i)<=1};
        // Only the pawn has distinct movement and capture directions.
        if(to[name])result+=mark(cx,cy,name!=="Pawn"||i===0,name!=="Pawn"||i!==0);
    }
    return result;
}
const rows=[
    ["King","One square in any","direction. Never move","into check."],
    ["Queen","Any distance along","a row, a column or","a diagonal."],
    ["Rook","Any distance along","a row or a column."],
    ["Bishop","Any distance along","a diagonal. It stays","on the same color."],
    ["Knight","Two squares, then one","at a right angle. It can","jump over pieces."],
    ["Pawn","Move one step forward.","Capture diagonally.","On its first move, a","pawn may advance two."]
];
function text(x,y,str,size,bold=false,color=ink,font="Georgia",spacing=0,anchor="start"){
    return `<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${color}" font-family="${font}" font-size="${size}" font-weight="${bold?700:400}" letter-spacing="${spacing}">${str}</text>`;
}
const stamp=(x,y,str,size=15,c=ink,anchor="start")=>text(x,y,str,size,true,c,"Arial",1.45,anchor);
const paper=`<defs><linearGradient id="gutter">
<stop stop-color="#bd905b"/><stop offset=".007" stop-color="#f4d9a8"/><stop offset=".05" stop-color="#fceac7"/>
<stop offset=".37" stop-color="#fff0d4"/><stop offset=".46" stop-color="#f6e0b6"/><stop offset=".495" stop-color="#be9e70"/><stop offset=".5" stop-color="#745435"/>
<stop offset=".507" stop-color="#d6b686"/><stop offset=".55" stop-color="#ffebc6"/><stop offset=".65" stop-color="#fff2d8"/>
<stop offset=".96" stop-color="#fbe8c2"/><stop offset=".994" stop-color="#f4d9a8"/><stop offset="1" stop-color="#b48b55"/>
</linearGradient></defs>`;
function spread(first){
let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="1536" viewBox="0 0 1024 768">${paper}`;
svg+=box(0,0,1024,768,"url(#gutter)");
for (const x of [33,549]) {
    svg+=box(x,52,442,3,ink)+box(x,58,442,1,ink);
    if(first===14)for(const y of [245,431])svg+=box(x,y,442,1.1,"#977f5e");
    svg+=box(x,621,442,2,ink);
}
svg+=text(33,41,"ENDGAME",30,true,ink,"Arial",-.9)+stamp(200,40,"THE CHESS MONTHLY",14)
    +stamp(475,40,first,16,red,"end")+stamp(549,40,first+1,16,red)
    +stamp(602,40,"A BEGINNER’S GUIDE",14)+stamp(991,40,"OCT 1968",14,ink,"end");
return svg;
}
let svg=spread(14);
rows.forEach(([name,...copy],i)=>{
    const x=i<3?33:549,y=75+(i%3)*186;
    svg+=diagram(name,x,y);
    const a=x+181,top=y+(copy.length===4?0:copy.length===3?11:22);
    svg+=glyph(name,a+18,top+20,38)+text(a+49,top+34,name,38,true);
    copy.forEach((s,j)=>svg+=text(a,top+70+j*26,s,21));
});
// Keep the entire key together on the left page.
for(const [y,move,capture,title] of [
    [650,true,false,"Move to an empty square"],
    [690,false,true,"Capture an enemy piece"],
    [730,true,true,"Move or capture"]
]){
    svg+=`<g transform="translate(58 ${y}) scale(1.38)">${mark(0,0,move,capture)}</g>`
        +text(94,y+8,title,23,true);
}
svg+=stamp(549,661,"CAPTURING A PIECE",21,red)
    +text(549,695,"To capture, move onto an enemy piece’s",21)
    +text(549,724,"square and remove it from the board.",21);
svg+="</svg>";

// Miniatures in standard coordinates. White is at the bottom in both examples.
function exampleBoard(left,files){
    const x=left+71,y=215,step=64;
    let art=box(x-2,y-2,324,324,ink);
    for(let i=0;i<5;i++){
        art+=text(x+step*(i+.5),y+347,files[i],23,true,ink,"Georgia",0,"middle");
        art+=text(x-21,y+step*(i+.5)+8,5-i,22,true,ink,"Georgia",0,"middle");
        for(let j=0;j<5;j++){
            const dark=(files.charCodeAt(i)-97+j)%2===0;
            art+=box(x+i*step,y+j*step,step+.1,step+.1,dark?"#9eae94":"#fff4da");
        }
    }
    return art;
}
const whiteKing=line("M50 4V23 M43 11H57",ink,5)
    +line("M50 20 C43 20 39 27 40 34 C21 19 0 44 12 58 L22 69 Q26 79 20 92 Q50 102 80 92 Q74 79 78 69 L88 58 C100 44 79 19 60 34 C61 27 57 20 50 20Z M40 34Q50 50 50 66Q50 50 60 34 M22 69Q50 61 78 69 M25 79Q50 72 75 79 M24 87Q50 80 76 87",ink,4.5,"#fffaf0");
pieces.WhiteKing=whiteKing;
pieces.WhitePawn=line("M16 94Q12 64 40 53C24 43 31 28 43 26C32 4 68 4 57 26C69 28 76 43 60 53Q88 64 84 94Z",ink,4.5,"#fffaf0");
let examples=spread(16);
function heading(x,name,a,b){
    return text(x,116,name,41,true)+text(x,157,a,22)+text(x,185,b,22);
}
examples+=heading(33,"Checkmate","The king is in check. If no legal move","can save it, the game is over.")
    +exampleBoard(33,"defgh")
    +glyph("King",264,375,50)+glyph("Queen",328,439,51)+glyph("WhiteKing",392,503,51)
    +line("M380 427L404 451 M404 427L380 451 M316 491L340 515 M340 491L316 515",red,5)
    +stamp(254,600,"WHITE TO MOVE",16,red,"middle")
    +text(33,660,"The queen on g2 attacks h1 and covers",21)
    +text(33,690,"both escape squares. The king on f3",21)
    +text(33,720,"protects the queen.",21);
examples+=heading(549,"Reading a move","Write the starting square first, then","the destination. Use four characters.")
    +exampleBoard(549,"cdefg")+glyph("WhitePawn",780,439,53)
    +line("M780 399V318 M766 335L780 318L794 335",red,6)
    +stamp(770,600,"WHITE’S FIRST MOVE",16,red,"middle")
    +text(549,660,"The pawn goes from e2 to e4.",22)
    +text(549,722,"e2",40,true)+line("M616 709H663 M651 699L663 709L651 719",red,4)
    +text(680,722,"e4",40,true)+text(753,718,"is written",22)+text(866,722,"e2e4",40,true,red);
examples+="</svg>";
async function render(svg,filename){
    const {data,info}=await sharp(Buffer.from(svg)).removeAlpha().raw().toBuffer({resolveWithObject:true});
    // Fine, deterministic print grain and wear at the exposed edges.
    let seed=1968;
    const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0) / 4294967296);
    for(let y=0;y<info.height;y++)for(let x=0;x<info.width;x++){
        const i=(y*info.width+x)*3,d=Math.min(y,x,info.width-x,info.height-y);
        const grain=(random()+random()-1)*12-Math.max(0,1-d/33)*(random()*32+5);
        for(let k=0;k<3;k++)data[i+k]=Math.min(255,Math.max(0,data[i+k]+grain));
    }
    await sharp(data,{raw:info}).png().toFile(filename);
}
render(svg,out).then(()=>render(examples,path.join(path.dirname(out),"Page16.png"))).catch(e=>{console.error(e);process.exitCode=1});
