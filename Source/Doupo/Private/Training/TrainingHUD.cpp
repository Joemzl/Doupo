#include "TrainingGameMode.h"
#include "Training/TrainingPawn.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"

void ATrainingHUD::BeginPlay()
{
    Super::BeginPlay();
    Abilities = LoadObject<UTexture2D>(nullptr,TEXT("/Game/Doupo/UI/Training/T_TrainingAbilities.T_TrainingAbilities"));
    if (!Abilities) UE_LOG(LogTemp,Warning,TEXT("M1HUD missing skill atlas, using key labels"));
}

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
    const FLinearColor Ink(.004f,.013f,.027f,.92f), Ivory(1,.955f,.84f), Jade(.27f,1,.8f),
        Gold(1,.72f,.32f), Dim(.69f,.83f,.83f), Faint(.38f,.58f,.61f,.44f);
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
        Label.EnableShadow(FLinearColor(0,0,0,.95f),FVector2D(Scale,Scale));
        Canvas->DrawItem(Label);
    };
    // Ink wash near the edges only. Two triangles per strip keep the gradient smooth.
    auto Wash = [&](float Left,float Top,float Right,float Bottom,float A,float B)
    {
        const FVector2D TL(Left*Scale,Top*Scale), TR(Right*Scale,Top*Scale);
        const FVector2D BL(Left*Scale,Bottom*Scale), BR(Right*Scale,Bottom*Scale);
        FLinearColor L = Ink, R = Ink;
        L.A = A;
        R.A = B;
        const FTexture* White = Canvas->DefaultTexture ? Canvas->DefaultTexture->GetResource() : nullptr;
        if (!White) return;
        FCanvasTriangleItem Item(TL,TR,BR,White);
        Item.BlendMode = SE_BLEND_Translucent;
        Item.TriangleList.SetNumZeroed(2);
        FCanvasUVTri& First = Item.TriangleList[0];
        First.V0_Color = L; First.V1_Color = First.V2_Color = R;
        FCanvasUVTri& Second = Item.TriangleList[1];
        Second.V0_Pos = BR; Second.V1_Pos = BL; Second.V2_Pos = TL;
        Second.V0_Color = R; Second.V1_Color = Second.V2_Color = L;
        Canvas->DrawItem(Item);
    };
    auto Key = [&](float X,float Y,float Width,const TCHAR* Value,bool Accent=false)
    {
        const auto Tone = Accent ? Gold : Dim;
        Box(X,Y,Width,30,Tone);
        Box(X+1.4f,Y+1.4f,Width-2.8f,27.2f,Ink);
        Text(Value,X+Width*.5f,Y+3,18,Accent ? Gold : Ivory,true);
    };
    if (!Pawn->IsReady())
    {
        Text(TEXT("修炼场加载中，请检查配置与场景"),W/2,H/2,24,Gold,true);
        return;
    }

    const int Step = int(G.Step);
    const bool Free = G.Step==ELesson::Free, Complete = G.Step==ELesson::Complete;
    const bool Chain = S.ChainUntil>=0;
    const float Pulse = .5f+.5f*FMath::Sin(S.Real*6.0);
    const TCHAR* Titles[] = {TEXT("自由练习"),TEXT("走近木桩"),TEXT("连续出拳"),TEXT("闪避拉开"),
        TEXT("吸掌牵引"),TEXT("八极崩"),TEXT("修炼完成")};
    const TCHAR* Prompts[] = {TEXT(""),TEXT("轻移鼠标转向，按 W 走近木桩"),TEXT("面向木桩，每拳命中后再点左键"),
        TEXT("按住 S 再按空格，向后闪避"),TEXT("按 1 拉近木桩，到位后立刻按 2"),
        TEXT("趁木桩被牵引到身前，接上八极崩"),TEXT("可继续练习，按 F5 重新教学")};

    const float End = Free ? 342.f : 556.f;
    const float Base = Free ? 94.f : 146.f;
    Wash(0,26,End-200,Base,.86f,.81f);
    Wash(End-200,26,End,Base,.81f,0);
    Line(44,44,44,78,Gold);
    Diamond(44,61,13,Gold);
    Diamond(44,61,5,Jade);
    Text(TEXT("萧家后山"),72,44,26,Ivory);
    Line(198,48,198,74,Faint);
    Text(Titles[Step],217,46,23,Complete ? Jade : Gold);
    if (!Free)
    {
        const bool Count = G.Step==ELesson::Punch || (G.Step==ELesson::Retreat && S.Move==EMove::Punch3);
        if (Count) Text(FString::Printf(TEXT("%d / 3"),G.Punches),362,47,21,Jade,true);
        for (int I=1; I<=5; ++I)
        {
            const float X = (Count ? 388 : 332)+I*24;
            const bool Done = I<Step || Complete;
            const auto Tone = Done ? Jade : I==Step ? Gold : Faint;
            if (I>1) Line(X-17,61,X-7,61,Faint);
            Diamond(X,61,6,Tone);
            if (Done) Box(X-2,59,4,4,Jade);
            if (I==Step) Diamond(X,61,8+Pulse*2,Gold);
        }
        Box(44,88,407,1,Faint);
        Box(44,88,80,1,Gold);
        FString Task = Prompts[Step];
        if (G.Step==ELesson::Approach && G.Walked && !G.Turned && S.Distance()<=140)
            Task = TEXT("轻移鼠标，转动镜头看向木桩");
        if (G.Step==ELesson::Retreat && G.Dodged) Task = TEXT("调整距离，离木桩 2.2 至 8 米");
        if (G.Step==ELesson::Finish && S.Following) Task = TEXT("保持朝向，等待八极崩命中");
        Text(Task,44,101,21,Ivory);
    }
    Wash(W-486,27,W-368,88,0,.72f);
    Wash(W-368,27,W,88,.72f,.85f);
    Key(W-386,43,49,TEXT("Tab"),S.Camera.Locked);
    Text(S.Camera.Locked ? TEXT("解锁") : TEXT("锁定"),W-327,46,18,Ivory);
    Key(W-251,43,33,TEXT("H"));
    Text(Free ? TEXT("教学") : TEXT("自由练习"),W-207,46,18,Ivory);
    Key(W-112,43,38,TEXT("F5"));
    Text(TEXT("重来"),W-64,46,18,Ivory);

    FVector2D Screen;
    if (PlayerOwner->ProjectWorldLocationToScreen(S.T+FVector(0,0,175),Screen,true))
    {
        const float X = Screen.X/Scale, Y = Screen.Y/Scale;
        const FLinearColor Mark = S.Camera.Locked ? Gold : Ivory;
        if (S.Camera.Locked)
        {
            Diamond(X,Y,10,Mark);
            Box(X-2,Y-2,4,4,Mark);
        }
        else { Line(X-7,Y-4,X,Y+2,Mark,2); Line(X+7,Y-4,X,Y+2,Mark,2); }
        Text(FString::Printf(TEXT("%.1f 米"),S.Distance()/100),X,Y-41,19,Mark,true);
    }
    const double Age = S.Real-Pawn->LastImpact;
    if (Age>=0 && Age<.68 && PlayerOwner->ProjectWorldLocationToScreen(Pawn->ImpactPoint,Screen,true))
    {
        FVector2D Player;
        const bool Left = PlayerOwner->ProjectWorldLocationToScreen(S.P+FVector(0,0,110),Player,true)
            && Player.X>Screen.X;
        const float X = Screen.X/Scale+(Left ? -1 : 1)*(114+18*Age);
        const float Y = Screen.Y/Scale-26-84*Age;
        Text(FString::FromInt(Pawn->LastDamage),FMath::Clamp(X,32.f,W-32),Y,Age<.12 ? 40 : 33,
            FLinearColor(1,.79f,.31f,FMath::Min(1.,(.68-Age)*5)),true);
    }

    const float Foot = H-84;
    Wash(0,Foot-51,307,Foot+52,.89f,.79f);
    Wash(307,Foot-51,418,Foot+52,.79f,0);
    Text(TEXT("斗 气"),41,Foot-40,21,Jade);
    Text(FString::Printf(TEXT("%d / %d"),FMath::FloorToInt(S.Qi+.0001),int(S.Rules.QiMax)),117,Foot-39,20,Ivory);
    Box(42,Foot-3,293,9,Faint);
    const float Fraction = FMath::Clamp(S.Qi/S.Rules.QiMax,0.,1.);
    Box(42,Foot-3,293*Fraction,9,Jade);
    Box(42,Foot-4,293*Fraction,1,Ivory);
    for (int I=1; I<10; ++I) Box(42+I*29.3f,Foot-4,2,10,Ink);
    Diamond(35,Foot+1,6,Gold);
    Diamond(341,Foot+1,6,Gold);
    Text(FString::Printf(TEXT("命中  %d    ·    伤害  %d"),S.Hits,S.Damage),42,Foot+16,17,Dim);

    // Keep the timed follow-up, hints and normal controls in a single safe area.
    const float Center = W/2;
    Wash(Center-248,Foot-28,Center-140,Foot+34,0,.82f);
    Wash(Center-140,Foot-28,Center+140,Foot+34,.82f,.82f);
    Wash(Center+140,Foot-28,Center+248,Foot+34,.82f,0);
    if (Chain)
    {
        const float Window = S.Rules.Pull.Active+S.Rules.Pull.Recovery+.55;
        const float Remaining = FMath::Clamp((S.ChainUntil-S.Clock)/Window,0.,1.);
        Text(TEXT("现在按 2  ·  八极崩"),Center,Foot-15,24,Gold,true);
        Box(Center-116,Foot+23,232,3,Faint);
        Box(Center-116,Foot+23,232*Remaining,3,Gold);
    }
    else if (!G.Hint.IsEmpty())
    {
        Text(G.Hint,Center,Foot-11,21,Complete ? Jade : Ivory,true);
    }
    else
    {
        Key(Center-136,Foot-12,61,TEXT("左键"),G.Step==ELesson::Punch);
        Text(TEXT("出拳"),Center-63,Foot-9,19,Ivory);
        Key(Center+15,Foot-12,61,TEXT("空格"),G.Step==ELesson::Retreat);
        Text(S.DodgeCD>0 ? FString::Printf(TEXT("%.1f 秒"),FMath::CeilToInt(S.DodgeCD*10)/10.) :
            FString(TEXT("闪避")),Center+88,Foot-9,19,S.DodgeCD>0 ? Gold : Ivory);
    }

    auto Ability = [&](int Index,float X,const TCHAR* Title,double CD,double Total,double Cost)
    {
        const bool Ready = CD<=1.e-6 && S.Qi>=Cost;
        const bool Emphasize = Ready && (Index==1 ? Chain : G.Step==ELesson::Pull);
        const float R = Emphasize ? 53+Pulse*2 : 50;
        const auto Tone = Index==0 ? Jade : Gold;
        if (Abilities)
        {
            const FLinearColor Tint = Ready ? FLinearColor::White : FLinearColor(.19f,.22f,.25f,.86f);
            DrawTexture(Abilities,(X-R)*Scale,(Foot-R)*Scale,2*R*Scale,2*R*Scale,
                Index*.5f,0,.5f,1,Tint,BLEND_Translucent);
        }
        if (CD>1.e-6 || Emphasize)
        {
            const float Proportion = Emphasize ? 1 : FMath::Clamp(1-CD/Total,0.,1.);
            const float Radius = R*.96f;
            FVector2D Prev(X,Foot-Radius);
            for (int I=1; I<=48; ++I)
            {
                const float A = 2*PI*I/48;
                const FVector2D Next(X+Radius*FMath::Sin(A),Foot-Radius*FMath::Cos(A));
                Line(Prev.X,Prev.Y,Next.X,Next.Y,I<=Proportion*48 ? Tone : Faint,2.5f);
                Prev = Next;
            }
        }
        if (CD>1.e-6)
            Text(FString::Printf(TEXT("%.1f"),FMath::CeilToInt(CD*10)/10.),X,Foot-17,24,Ivory,true);
        Key(X-48,Foot+18,31,Index==0 ? TEXT("1") : TEXT("2"),Emphasize);
        Text(Title,X+57,Foot-29,22,Emphasize ? Tone : Ivory);
        Text(S.Qi<Cost && CD<=1.e-6 ? FString(TEXT("斗气不足")) :
            FString::Printf(TEXT("消耗 %d"),int(Cost)),X+57,Foot+8,17,Ready ? Tone : Dim);
    };
    Wash(W-493,Foot-51,W-380,Foot+52,0,.81f);
    Wash(W-380,Foot-51,W,Foot+52,.81f,.86f);
    Ability(0,W-350,TEXT("吸掌"),S.PullCD,S.Rules.PullCooldown,S.Rules.PullCost);
    Ability(1,W-161,TEXT("八极崩"),S.BurstCD,S.Rules.BurstCooldown,S.Rules.BurstCost);
}
