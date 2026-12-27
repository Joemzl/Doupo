#include "Training/TrainingLoop.h"

namespace Doupo::Training
{
void FGuide::Prompt(const TCHAR* Text, double Now, FName Event)
{
    HintEvent = Event;
    Hint = Text;
    Until = Now+1.8;
}

void FGuide::Observe(double Distance, bool Walk, bool Turn, double Now)
{
    if (Now>=Until) Hint.Reset();
    if (Step==ELesson::Approach)
    {
        Walked |= Walk;
        Turned |= Turn;
        if (Walked && Turned && Distance<=LessonDistance+.0001) Step = ELesson::Punch;
    }
    if (Step==ELesson::Retreat && Dodged && Distance>220 && Distance<=800)
    {
        Step = ELesson::Pull;
        Hint.Reset();
    }
}

void FGuide::OnCue(const FCue& C)
{
    const FName Event = C.Kind;
    if (Event==TEXT("Cooldown")) Prompt(TEXT("斗技冷却中，请稍候"),C.Real,Event);
    if (Event==TEXT("Exhausted")) Prompt(TEXT("斗气不足，出拳回气"),C.Real,Event);
    if (Event==TEXT("AirDodgeDenied")) Prompt(TEXT("落地后再按空格闪避"),C.Real,Event);
    if (Event==TEXT("JumpDenied")) Prompt(TEXT("落地并收招后再起跳"),C.Real);
    if (Event==TEXT("DodgeDenied")) Prompt(TEXT("等收招或闪避恢复后再试"),C.Real,Event);
    if (Event==TEXT("Far")) Prompt(TEXT("靠近到 8 米内"),C.Real,Event);
    if (Event==TEXT("Near")) Prompt(TEXT("退到 2.2 米外，再用吸掌"),C.Real,Event);
    if (Event==TEXT("Obstructed") || Event==TEXT("Blocked")) Prompt(TEXT("绕开岩石，正对木桩"),C.Real,Event);
    // The action which breaks a follow-up starts at that exact timestamp.
    // Its own miss must not replace the explanation before it can be read.
    if (Event==TEXT("Start") && C.Move==EMove::Burst && InterruptedAt>=0 && C.Real-InterruptedAt<=.40)
    {
        Prompt(Reason==EChainBreak::Expired ? TEXT("接招时间已过，退开再用吸掌") :
            TEXT("连招中断，退开再用吸掌"),C.Real,TEXT("Interrupted"));
    }
    else if (Event==TEXT("Start") && C.Real!=InterruptedAt)
    {
        InterruptedAt = -1;
        Reason = EChainBreak::None;
        Hint.Reset();
    }
    if (Event==TEXT("Miss") && C.Move!=EMove::Pull && InterruptedAt<0) Prompt(TEXT("挥空了，靠近并面向木桩"),C.Real);
    if (Event==TEXT("Interrupted"))
    {
        InterruptedAt = C.Real;
        Reason = C.Cause;
        if (Step==ELesson::Finish) Step = ELesson::Pull;
        Prompt(Reason==EChainBreak::Miss ? TEXT("接招挥空，靠近并面向木桩") :
            Reason==EChainBreak::Expired ? TEXT("接招时间已过，退开再用吸掌") :
            TEXT("连招中断，退开再用吸掌"),C.Real,TEXT("Interrupted"));
    }
    if (Step==ELesson::Punch)
    {
        const int Index = int(C.Move)-int(EMove::Punch1)+1;
        if (Event==TEXT("Hit") && Index==Punches+1 && Index<=3)
        {
            if (++Punches==3) Step = ELesson::Retreat;
        }
        else if (Event==TEXT("Miss") && Index>=1 && Index<=3)
        {
            // The miss prompt above already explains how to regain contact.
            Punches = 0;
        }
        else if (Punches>0 && (Event==TEXT("Break") ||
                 (Event==TEXT("Start") && Index!=Punches+1)))
        {
            Punches = 0;
            Prompt(TEXT("连拳中断，重新打出三拳"),C.Real);
        }
        else if (Event==TEXT("Start") && Punches==0 && (Index==2 || Index==3))
        {
            Prompt(TEXT("等收招后停一拍，再打三拳"),C.Real);
        }
    }
    if (Step==ELesson::Retreat && Event==TEXT("DodgeEnd"))
    {
        Dodged = true;
        Prompt(TEXT("朝空地闪，再转回来看木桩"),C.Real);
        Observe(C.Range,false,false,C.Real);
    }
    if (Event==TEXT("Arrive"))
    {
        Hint.Reset();
        if (Step==ELesson::Pull) Step = ELesson::Finish;
    }
    if (Event==TEXT("Chain"))
    {
        if (Step==ELesson::Finish) Step = ELesson::Complete;
        if (Step==ELesson::Retreat && !Dodged)
            Prompt(TEXT("本次连招命中，教学还缺后闪"),C.Real,TEXT("MissedDodge"));
        else Prompt(TEXT("吸掌接八极崩  ·  连招成功"),C.Real);
    }
}
}
