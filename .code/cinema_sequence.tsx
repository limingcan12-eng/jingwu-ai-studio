import React, {useEffect, useRef} from 'react';
import {createRoot} from 'react-dom/client';
import {Player, type PlayerRef} from '@remotion/player';
import {
  AbsoluteFill, Audio, Composition, Img, Sequence, interpolate, registerRoot, staticFile,
  useCurrentFrame, useVideoConfig,
} from 'remotion';

type ShotKind = 'reveal' | 'macro' | 'burst' | 'orbit' | 'lockup';
type Shot = {kind: ShotKind; frames: number; line: string};
type Campaign = {name: string; brand: string; headline: string; word: string; shots: Shot[]};

const demo: Campaign = {
  name: '米白色头戴式耳机',
  brand: 'JINGWU STUDIO',
  headline: '米白之间，自有回响',
  word: 'ECHO',
  shots: [
    {kind: 'reveal', frames: 72, line: '01  /  轮廓'},
    {kind: 'macro', frames: 96, line: '02  /  细节'},
    {kind: 'burst', frames: 120, line: '03  /  穿越'},
    {kind: 'orbit', frames: 120, line: '04  /  光场'},
    {kind: 'lockup', frames: 72, line: '05  /  回响'},
  ],
};

function fromTo(t: number, a: number, b: number) {return a + (b - a) * t;}

function Subject({size, x, y, turn, lean, exposure = 1}: {
  size: number; x: number; y: number; turn: number; lean: number; exposure?: number;
}) {
  return <Img src={staticFile('subject.png')} style={{
    position: 'absolute', width: size, left: x, top: y, transformOrigin: '50% 50%',
    transform: `translate(-50%,-50%) perspective(1200px) rotateY(${turn}deg) rotateZ(${lean}deg)`,
    filter: `brightness(${exposure}) drop-shadow(12px 36px 46px #05050ba8)`,
  }}/>;
}

function Dust({time, forward}: {time: number; forward: boolean}) {
  return <AbsoluteFill style={{pointerEvents: 'none'}}>{Array.from({length: forward ? 16 : 34}, (_, index) => {
    const initial = ((index * 23.137) % 100) / 100;
    const angle = index * 2.399;
    const distance = ((initial + time * (forward ? 1.25 : .38)) % 1) ** 2;
    const x = 50 + Math.cos(angle) * distance * 76;
    const y = 51 + Math.sin(angle) * distance * 74;
    const width = forward ? 4 + distance * 42 : 2 + distance * 7;
    return <span key={index} style={{position: 'absolute', left: `${x}%`, top: `${y}%`, width,
      height: forward ? 3 : width, transform: `rotate(${angle}rad)`, borderRadius: '50%',
      backgroundColor: forward ? '#ffe6be' : '#f4b68a', boxShadow: '0 0 12px #e78752',
      opacity: forward ? distance * .7 : .15 + distance * .45}}/>;
  })}</AbsoluteFill>;
}

function Lines({t, foreground = false, cool = false}: {t: number; foreground?: boolean; cool?: boolean}) {
  return <AbsoluteFill style={{position:'absolute', justifyContent:'center',alignItems:'center',perspective:1100}}>
    {Array.from({length: foreground ? 2 : 4}, (_, index) => {
      const depth = foreground ? index + 1 : index + 3;
      const scale = 1 + t * (foreground ? 1.5 : .64) - depth * .135;
      return <div key={index} style={{
        position: 'absolute', width: 780, height: 660,
        transform: `translate(10px,45px) rotateX(13deg) rotateY(${-23+11*t}deg) rotateZ(-19deg) scale(${scale})`,
        border: `${foreground ? 5 : 2}px solid ${cool ? '#58c0ff' : '#ee9b6f'}`,
        clipPath: foreground ? 'polygon(0% 73%,36% 73%,36% 100%,69% 100%,69% 64%,100% 64%,100% 100%,0% 100%)' : undefined,
        boxShadow: cool ? '0 0 22px #2780c7' : '0 0 19px #be5537', opacity: foreground ? .83 : .61 - .09*index,
      }}/>;
    })}
  </AbsoluteFill>;
}

function Sweep({p, cool = false}: {p: number; cool?: boolean}) {
  return <AbsoluteFill style={{pointerEvents:'none', mixBlendMode:'screen',
    background: `linear-gradient(119deg,transparent ${p-16}%,${cool ? '#5bb9ff36' : '#ffb07644'} ${p-4}%,${cool ? '#6fbefa61' : '#ffd6b76c'} ${p}%,transparent ${p+7}%)`}}/>;
}

function StoryFrame({shot, campaign}: {shot: Shot; campaign: Campaign}) {
  const frame = useCurrentFrame();
  const t = frame / (shot.frames - 1);
  const p = 1 - (1 - t) ** 3;
  const {width, height} = useVideoConfig();
  const burst = shot.kind === 'burst';
  const orbit = shot.kind === 'orbit';
  const intro = shot.kind === 'reveal';
  const macro = shot.kind === 'macro';
  const final = shot.kind === 'lockup';
  const light = burst ? 'radial-gradient(ellipse at 68% 56%,#78343d,#1d1026 61%,#0b080f)' :
    orbit ? 'radial-gradient(ellipse at 62% 53%,#295aa0,#102345 54%,#060c16)' :
    'radial-gradient(ellipse at 66% 47%,#40252a,#180f19 55%,#07070e)';
  const typeColor = orbit ? '#b7e6ff' : '#fae6ce';
  const hit = burst ? interpolate(frame, [0, 15, 18, 36], [0, 0, .62, 0], {extrapolateRight:'clamp'}) : 0;

  return <AbsoluteFill style={{background:light, overflow:'hidden', color:typeColor, fontFamily:'Bahnschrift, Microsoft YaHei, sans-serif'}}>
    {(burst || orbit) && <Lines t={t} cool={orbit}/>}
    {intro && <div style={{position:'absolute',left:0,top:'53%',width,height:2,background:'#d79d7b',
      boxShadow:'0 0 18px #d77956',transform:'rotate(-15deg)',opacity:fromTo(t,.19,.62)}}/>}
    {!macro && !intro && <div style={{position:'absolute', left: final ? 54 : fromTo(p,-240,40),
      top: final ? 220 : 142, fontSize:final ? 220 : orbit ? 266 : 308, fontFamily:'Impact, Arial Black, sans-serif',
      letterSpacing:-8, lineHeight:1, opacity: final ? .19 : orbit ? .52 : .85}}>{campaign.word}</div>}
    <Dust time={t} forward={false}/>
    {intro && <Subject size={fromTo(t,615,740)} x={fromTo(p,529,465)} y={640}
      turn={fromTo(t,-17,-4)} lean={fromTo(t,-14,-9)} exposure={fromTo(p,.28,1.06)}/>}
    {macro && <Subject size={fromTo(t,1435,1625)} x={fromTo(t,180,107)} y={fromTo(t,219,137)}
      turn={fromTo(t,-9,4)} lean={-13} exposure={fromTo(t,.8,1.16)}/>}
    {burst && <Subject size={fromTo(p,460,815)} x={fromTo(t,555,475)} y={fromTo(t,736,630)}
      turn={fromTo(p,-28,9)} lean={fromTo(p,-24,-9)} exposure={fromTo(p,.76,1.1)}/>}
    {orbit && <Subject size={fromTo(t,688,730)} x={fromTo(t,493,404)} y={fromTo(t,642,614)}
      turn={fromTo(t,18,-15)} lean={fromTo(t,11,-12)} exposure={fromTo(t,1.13,.93)}/>}
    {final && <Subject size={fromTo(t,552,571)} x={455} y={577} turn={-7} lean={-13}/>}
    {(burst || orbit) && <Lines t={t} foreground cool={orbit}/>}
    {(burst || orbit) && <Dust time={t} forward/>}
    {(intro || macro || orbit) && <Sweep p={fromTo(t,4,119)} cool={orbit}/>}
    {burst && <AbsoluteFill style={{backgroundColor:'#ffd5a6',opacity:hit,pointerEvents:'none'}}/>}
    {macro && <AbsoluteFill style={{background:'linear-gradient(transparent 59%,#0a080f5c 73%,#0a080fec 100%)'}}/>}
    <div style={{position:'absolute',top:50,left:53,right:53,borderBottom:'1px solid #e1b49775',
      paddingBottom:18,fontSize:19,letterSpacing:3,display:'flex',justifyContent:'space-between'}}>
      <span>{campaign.brand}</span><span>{shot.line}</span>
    </div>
    {macro && <div style={{position:'absolute',top:926,left:53,fontFamily:'Microsoft YaHei, sans-serif'}}>
      <div style={{fontSize:24,letterSpacing:7,color:'#f4bd91'}}>DETAIL STUDY</div>
      <div style={{fontSize:49,marginTop:16}}>光沿轮廓行走</div>
    </div>}
    {final && <div style={{position:'absolute',left:55,right:55,top:940,fontFamily:'SimSun, serif'}}>
      <div style={{fontSize:62}}>{campaign.headline}</div>
      <div style={{marginTop:41,fontSize:24,fontFamily:'Microsoft YaHei, sans-serif'}}>{campaign.name}</div>
    </div>}
  </AbsoluteFill>;
}

function Film(campaign: Campaign) {
  let cursor = 0;
  return <AbsoluteFill>
    <Audio src={staticFile('score.wav')}/>
    {campaign.shots.map((shot, index) => {
      const start = cursor;
      cursor += shot.frames;
      return <Sequence key={index} name={shot.line} from={start} durationInFrames={shot.frames}>
        <StoryFrame shot={shot} campaign={campaign}/>
      </Sequence>;
    })}
  </AbsoluteFill>;
}

registerRoot(() => <Composition id="JingwuCinema" component={Film} width={936} height={1170} fps={24}
  durationInFrames={480} defaultProps={demo} calculateMetadata={({props})=>({
    durationInFrames: props.shots.reduce((frames, shot)=>frames+shot.frames,0),
  })}/>);

type CaptureWindow = Window & {cinemaInput?: Campaign; seekCinema?: (frame:number)=>void};
const captureWindow = window as CaptureWindow;
if (captureWindow.cinemaInput) {
  const campaign = captureWindow.cinemaInput;
  const mount = document.createElement('div');
  mount.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:#08070d';
  document.body.append(mount);
  const Capture = () => {
    const player = useRef<PlayerRef>(null);
    useEffect(()=>{
      captureWindow.seekCinema = frame=>player.current?.seekTo(frame);
      return ()=>{delete captureWindow.seekCinema;};
    },[]);
    return <Player ref={player} component={Film} inputProps={campaign}
      durationInFrames={campaign.shots.reduce((total, shot)=>total+shot.frames,0)}
      compositionWidth={936} compositionHeight={1170} fps={24} numberOfSharedAudioTags={0}
      initiallyMuted controls={false} style={{width:'100%',height:'100%'}} />;
  };
  createRoot(mount).render(<Capture/>);
}
