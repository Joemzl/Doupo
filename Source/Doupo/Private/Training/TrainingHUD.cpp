#include "TrainingGameMode.h"
#include "Training/TrainingPawn.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"

void ATrainingHUD::DrawHUD()
{
    Super::DrawHUD();
    using namespace Doupo::Training;
    const auto* Pawn = Cast<ATrainingPawn>(GetOwningPawn());
    if (!Canvas || !Pawn || Pawn->HideOverlay) return;
    const FLoop& S = Pawn->GetLoop();
    const FGuide& G = S.Guide;
    const float Scale = FMath::Min(Canvas->SizeX/1440.f,Canvas->SizeY/810.f);
    if (Scale<=0) return;
    const float W = Canvas->SizeX/Scale, H = Canvas->SizeY/Scale;
    const FLinearColor Ink(.006f,.019f,.032f,.83f), Ivory(1,.95f,.82f), Jade(.25f,1,.81f),
        Gold(1,.68f,.24f), Dim(.61f,.77f,.8f), Faint(.41f,.64f,.63f,.32f);
    auto Box = [&](float X,float Y,float Width,float Height,FLinearColor Color)
    {
        DrawRect(Color,X*Scale,Y*Scale,Width*Scale,Height*Scale);
    };
    auto Line = [&](float X,float Y,float U,float V,FLinearColor Color,float Thick=1.5f)
    {
        DrawLine(X*Scale,Y*Scale,U*Scale,V*Scale,Color,FMath::Max(1.f,Scale*Thick));
    };
    auto Diamond = [&](float X,float Y,float R,FLinearColor Color)
    {
        for (int Sign : {-1,1})
        {
            Line(X-R,Y,X,Y+Sign*R,Color);
            Line(X+R,Y,X,Y+Sign*R,Color);
        }
    };
    auto Text = [&](const FString& Value,float X,float Y,int Size,FLinearColor Color,bool Center=false)
    {
        const UFont* Font = UEngine::GetMediumFont();
        if (!Font) return;
        FCanvasTextItem Label(FVector2D(X*Scale,Y*Scale),FText::FromString(Value),Font,Color);
        Label.SlateFontInfo = Font->GetLegacySlateFontInfo();
        Label.SlateFontInfo->Size = FMath::Max(8,FMath::RoundToInt(Size*Scale*.77f));
        Label.bCentreX = Center;
        Label.EnableShadow(FLinearColor(0,0,0,.85f),FVector2D(1,1));
        Canvas->DrawItem(Label);
    };
    auto Panel = [&](float X,float Y,float Width,float Height)
    {
        Box(X,Y,Width,Height,Ink);
        Box(X,Y,Width,1,Faint);
        Box(X,Y+Height-1,Width,1,Faint);
        Line(X,Y,X,Y+Height,Gold,2);
    };
    if (!Pawn->IsReady())
    {
        Text(TEXT("修炼场加载中，请检查配置与场景"),W/2,H/2,24,Gold,true);
        return;
    }

    const int Step = int(G.Step);
    const bool Free = G.Step==ELesson::Free;
    const bool Complete = G.Step==ELesson::Complete;
    const TCHAR* Titles[] = {TEXT("自由练习"),TEXT("走近"),TEXT("出拳"),TEXT("拉开"),TEXT("牵引"),TEXT("收招"),TEXT("修炼完成")};
    const TCHAR* Prompts[] = {TEXT(""),TEXT("WASD 移动，鼠标转身，靠近木桩"),TEXT("对准木桩，命中后再点左键，连打三拳"),
        TEXT("面向木桩，按住 S 再按空格向后闪"),TEXT("对准木桩按 1，等木桩到位再按 2"),TEXT("现在按 2，用八极崩击中木桩"),TEXT("可继续练习，按 F5 从头再来")};
    Panel(40,36,Free ? 290 : 456,Free ? 58 : 118);
    Diamond(68,65,12,Gold);
    Diamond(68,65,5,Gold);
    Text(TEXT("萧家后山"),94,50,23,Ivory);
    Line(206,53,206,77,Faint);
    Text(Titles[Step],225,51,21,Complete ? Jade : Gold);
    if (!Free)
    {
        for (int I=1; I<=5; ++I)
        {
            const float X = 318+I*28;
            if (I>1) Line(X-21,65,X-7,65,Faint);
            Diamond(X,65,7,I<=Step ? Gold : Faint);
            if (I<Step || Complete) Box(X-2,63,4,4,Jade);
        }
        Line(64,89,466,89,Faint);
        FString Task = Prompts[Step];
        if (G.Step==ELesson::Approach && G.Walked && !G.Turned && S.Distance()<=140)
            Task = TEXT("轻移鼠标，转动镜头看向木桩");
        if (G.Step==ELesson::Retreat && G.Dodged) Task = TEXT("调整距离，离木桩 2.2 至 8 米");
        if (G.Step==ELesson::Finish && S.Following) Task = TEXT("保持朝向，等待八极崩命中");
        Text(Task,63,105,20,Ivory);
    }
    Panel(W-382,36,342,52);
    Text(S.Camera.Locked ? TEXT("Tab  解锁") : TEXT("Tab  锁定"),W-362,50,18,Ivory);
    Text(Free ? TEXT("H  教学") : TEXT("H  自由练习"),W-250,50,18,Dim);
    Text(TEXT("F5  重来"),W-132,50,18,Gold);

    FVector2D Screen;
    if (PlayerOwner->ProjectWorldLocationToScreen(S.T+FVector(0,0,175),Screen,true))
    {
        const float X = Screen.X/Scale, Y = Screen.Y/Scale;
        const FLinearColor Mark = S.Camera.Locked ? Gold : Ivory;
        if (S.Camera.Locked) Diamond(X,Y,10,Mark);
        else { Line(X-6,Y-4,X,Y+2,Mark); Line(X+6,Y-4,X,Y+2,Mark); }
        Text(FString::Printf(TEXT("%.1f 米"),S.Distance()/100),X,Y-40,17,Mark,true);
    }
    const double Age = S.Real-Pawn->LastImpact;
    if (Age<.68 && PlayerOwner->ProjectWorldLocationToScreen(Pawn->ImpactPoint,Screen,true))
    {
        const float X = Screen.X/Scale, Y = Screen.Y/Scale;
        if (Age<.19)
        {
            for (int J=0; J<8; ++J)
            {
                const float U = FMath::Cos(J*PI/4), V = FMath::Sin(J*PI/4);
                const float R = 10+170*Age;
                Line(X+U*R,Y+V*R,X+U*(R+11),Y+V*(R+11),Gold,2);
            }
        }
        Text(FString::FromInt(Pawn->LastDamage),X+60,Y-55-55*Age,Age<.12 ? 38 : 30,
            FLinearColor(1,.78f,.31f,FMath::Min(1.,(.68-Age)*5)),true);
    }
    if (S.ChainUntil>=0)
    {
        Panel(W/2-122,H*.68,244,52);
        Text(TEXT("现在按 2  ·  八极崩"),W/2,H*.68+10,23,Jade,true);
        Box(W/2-122,H*.68+50,244*FMath::Clamp(S.ChainUntil-S.Clock,0.,1.),3,Jade);
    }
    else if (!G.Hint.IsEmpty())
    {
        Box(W/2-210,H*.72,420,46,Ink);
        Text(G.Hint,W/2,H*.72+10,20,Ivory,true);
    }
    else if (G.Step==ELesson::Punch || (G.Step==ELesson::Retreat && S.Move==EMove::Punch3))
        Text(FString::Printf(TEXT("拳法   %d / 3"),G.Punches),W/2,H*.72,22,Gold,true);

    const float Base = H-128;
    Panel(40,Base,330,88);
    Text(TEXT("斗 气"),62,Base+14,20,Jade);
    Text(FString::Printf(TEXT("%d / %d"),FMath::FloorToInt(S.Qi+.0001),int(S.Rules.QiMax)),128,Base+15,19,Ivory);
    Text(FString::Printf(TEXT("%d 击   %d 伤害"),S.Hits,S.Damage),243,Base+17,16,Dim);
    Box(62,Base+54,284,10,Faint);
    Box(62,Base+54,284*S.Qi/S.Rules.QiMax,10,Jade);
    for (int I=1; I<10; ++I) Box(62+I*28.4,Base+54,2,10,Ink);
    auto Ability = [&](float X,const TCHAR* Key,const TCHAR* Title,double CD,double Total,double Cost)
    {
        const bool Active = CD<=1.e-6 && S.Qi>=Cost;
        const FLinearColor Tone = Active ? Jade : Dim;
        Panel(X,Base,152,88);
        Diamond(X+31,Base+42,19,Tone);
        Text(Key,X+31,Base+28,20,Tone,true);
        Text(Title,X+62,Base+12,20,Ivory);
        Text(CD>1.e-6 ? FString::Printf(TEXT("%.1f 秒"),FMath::CeilToInt(CD*10)/10.) :
            Cost>0 ? FString::Printf(TEXT("消耗 %d"),int(Cost)) : FString(TEXT("就绪")),X+62,Base+46,16,Tone);
        Box(X,Base+85,152*(1-CD/Total),3,Tone);
    };
    Ability(W-360,TEXT("1"),TEXT("吸掌"),S.PullCD,S.Rules.PullCooldown,S.Rules.PullCost);
    Ability(W-192,TEXT("2"),TEXT("八极崩"),S.BurstCD,S.Rules.BurstCooldown,S.Rules.BurstCost);
    Box(W-673,Base+22,294,46,Ink);
    Text(S.DodgeCD>0 ? FString::Printf(TEXT("左键  出拳      空格  闪避 %.1f 秒"),S.DodgeCD) :
        FString(TEXT("左键  出拳      空格  闪避")),W-526,H-94,18,Ivory,true);
}
