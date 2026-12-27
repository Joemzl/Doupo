#include "TrainingGameMode.h"
#include "Training/TrainingPawn.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "Misc/PackageName.h"

namespace
{
// Slate rounds CJK glyphs to a minimum of eight points. Preserve enough
// physical space for those glyphs in a docked PIE viewport as well.
struct FTrainingLayout
{
    float Scale;
    float Legend;
    bool Compact;
    explicit FTrainingLayout(float Width, float Height)
    {
        const float Fit = FMath::Min(Width/1440.f,Height/810.f);
        const float Narrow = FMath::Min3(.50f,Width/1240.f,Height/670.f);
        Scale = FMath::Max(Fit,Narrow);
        Compact = Scale>0 && Scale<.38f;
        if (Compact) Scale = .45f;
        Legend = Scale>0 ? FMath::Clamp(.58f/Scale,1.f,1.5f) : 1.f;
    }
};

// The tenths display used to say 1.4 m for a 141 cm miss and 2.2 m
// for a valid 221 cm pull. Preserve the side of each gameplay threshold.
FString RangeLabel(const Doupo::Training::FLoop& S)
{
    const double Cm = S.Distance();
    for (double Limit : {S.Guide.LessonDistance,double(S.Rules.PullStop),double(S.Rules.Pull.Range)})
    {
        if (FMath::Abs(Cm-Limit)>5.) continue;
        const double Tolerance = Limit==S.Guide.LessonDistance ? .0001 : .000001;
        int32 Rounded = FMath::RoundToInt(Cm);
        if (Cm>Limit+Tolerance && Rounded<=Limit) ++Rounded;
        return FString::Printf(TEXT("%.2f 米"),Rounded/100.);
    }
    return FString::Printf(TEXT("%.1f 米"),Cm/100.);
}

const TCHAR* EntryMessage(ETrainingEntry Entry)
{
    switch (Entry)
    {
    case ETrainingEntry::Ready: return TEXT("");
    case ETrainingEntry::Loading: return TEXT("正在进入萧家后山…");
    case ETrainingEntry::Configuration: return TEXT("战斗配置读取失败，请核对 combat_params.json 后重开");
    case ETrainingEntry::Court: return TEXT("后山场景或木桩缺失，请补齐场景包后重开");
    case ETrainingEntry::Character: return TEXT("青衣角色或动作缺失，请补齐角色包后重开");
    case ETrainingEntry::Effects: return TEXT("斗技特效缺失，请补齐特效包后重开");
    case ETrainingEntry::Materials: return TEXT("正在等待角色材质，若持续无响应请检查编译后重开");
    default: return TEXT("仍在加载后山，若持续无响应请检查场景包后重开");
    }
}

bool NeedsSideStep(const Doupo::Training::FLoop& S)
{
    const FVector Away = (S.P-S.T).GetSafeNormal2D();
    const double Retreat = S.Rules.PullStop-S.Distance()+40;
    return S.Distance()<=S.Rules.PullStop+.000001 &&
        (S.Guide.RetreatBlocked || (S.P+Away*Retreat).Size2D()>=600-S.Rules.Radius);
}

using namespace Doupo::Training;

enum class EPullHint { Ready, Wait, Near, Far, Aim, Obstacle, Cooldown, Qi, Busy };

EPullHint PullHint(const FLoop& S)
{
    const bool Started=S.Move==EMove::Pull && (S.Stage==EStage::Windup || S.Stage==EStage::Travel);
    const auto Path=S.PullPath(Started ? S.Facing : S.Aim(),true);
    if (Path==EPullPath::Near) return EPullHint::Near;
    if (Path==EPullPath::Far) return EPullHint::Far;
    if (Path==EPullPath::OffAxis) return EPullHint::Aim;
    if (Path!=EPullPath::Open) return EPullHint::Obstacle;
    if (S.BurstCD>1.e-6 || (!Started && S.PullCD>1.e-6)) return EPullHint::Cooldown;
    if (S.Qi+1.e-6<S.Rules.BurstCost+(Started ? 0. : S.Rules.PullCost)) return EPullHint::Qi;
    if (Started) return S.Stage==EStage::Travel ? EPullHint::Wait : EPullHint::Busy;
    return S.Stage==EStage::Ready ? EPullHint::Ready : EPullHint::Busy;
}

bool RecommendPull(const FLoop& S)
{
    return S.Guide.Step==ELesson::Pull && PullHint(S)==EPullHint::Ready;
}

bool RecommendBurst(const FLoop& S)
{
    return S.ChainUntil>=0 && S.BurstCD<=1.e-6 && S.Qi+1.e-6>=S.Rules.BurstCost && S.InReach(S.Rules.Burst);
}

const TCHAR* FollowUp(const Doupo::Training::FLoop& S)
{
    if (S.BurstCD>.000001) return TEXT("八极崩冷却中");
    if (S.Qi+.000001<S.Rules.BurstCost) return TEXT("斗气不足，出拳回气");
    if (!S.InReach(S.Rules.Burst))
        return !S.Camera.Locked && (S.Aim() | (S.T-S.P).GetSafeNormal2D())<.9 ?
            TEXT("转向木桩，或按 Tab 锁定") : TEXT("距离或路径受限，靠近再接招");
    if (!S.Guide.Hint.IsEmpty() && S.Guide.HintEvent=="Cooldown" &&
        S.Guide.RejectedMove==Doupo::Training::EMove::Pull && S.PullCD>1.e-6)
        return TEXT("吸掌冷却中  ·  现在按 2");
    return TEXT("现在按 2  ·  八极崩");
}

// Credit the last hit while it is active. The first frame that accepts a
// dodge switches the title, instruction and highlighted key together.
Doupo::Training::ELesson DisplayLesson(const Doupo::Training::FLoop& S)
{
    using namespace Doupo::Training;
    if (S.Guide.Step==ELesson::Retreat && S.Guide.Punches==3 &&
        S.Move==EMove::Punch3 && S.Stage==EStage::Active)
        return ELesson::Punch;
    return S.Guide.Step;
}

// The view rectangle excludes the bottom action strip. A target behind
// the camera has no forward projection. Only that case needs a turn hint.
FVector2D EdgeDirection(bool InFront,FVector2D Point,double W,double H,bool Right)
{
    if (!InFront) return {Right ? 1. : -1.,0.};
    const double X=(Point.X-W*.5)/(W*.5-42.);
    const double Y=(Point.Y-(H-130.)*.5)/((H-130.)*.5);
    return FMath::Abs(Y)>=FMath::Abs(X) ? FVector2D(0.,Y<0 ? -1. : 1.) :
        FVector2D(X<0 ? -1. : 1.,0.);
}

bool RecommendDodge(const Doupo::Training::FLoop& S)
{
    using namespace Doupo::Training;
    return S.Guide.Step==ELesson::Retreat && !S.Guide.Dodged && S.CanDodge() &&
        S.ChainUntil<0. && !S.Following && (S.Camera.Locked || (S.Aim() | (S.T-S.P).GetSafeNormal2D())>=.77);
}

FString Objective(const Doupo::Training::FLoop& S)
{
    using namespace Doupo::Training;
    const FGuide& G = S.Guide;
    const double Distance = S.Distance();
    // An early combat chain is optional. Keep the missing lesson visible,
    // but don't ask for a dodge during an open follow-up window.
    if ((G.Step==ELesson::Approach || G.Step==ELesson::Punch || G.Step==ELesson::Retreat) &&
        (S.ChainUntil>=0. || S.Following || (S.Move==EMove::Pull && S.Stage==EStage::Travel)))
    {
        if (G.Step==ELesson::Retreat && !G.Dodged) return TEXT("可先完成连招，教学还缺后闪");
        return TEXT("本次接招不推进当前教学");
    }
    if (G.Step==ELesson::Approach)
    {
        if (!S.Camera.Locked && G.Walked && !G.Turned && Distance<=G.LessonDistance+.0001)
            return TEXT("轻移鼠标，或按 Tab 锁定木桩");
        if (!G.Walked && Distance<=G.LessonDistance+.0001)
            return S.Camera.Locked ? TEXT("按 A 或 D 侧移一步") : TEXT("按 A 或 D 侧移一步，转向木桩");
        if (G.ApproachBlocked)
        {
            if (!S.Camera.Locked) return TEXT("按 Tab 锁定，再侧移绕开岩石");
            if (G.Bypass<0) return TEXT("前路受阻，按 A 向左绕开岩石");
            if (G.Bypass>0) return TEXT("前路受阻，按 D 向右绕开岩石");
            return TEXT("前路受阻，先退一步再侧移");
        }
        if (S.Camera.Locked) return FString::Printf(TEXT("按 W 走到木桩前 %s 米内"),*FString::SanitizeFloat(G.LessonDistance/100.));
        const FVector Path = S.T-S.P;
        const FVector Forward = FRotator(0,S.Camera.Yaw,0).Vector();
        const double Ahead = Forward | Path;
        if (Ahead<=0 || (Path-Forward*Ahead).Size2D()>S.StopDistance)
            return TEXT("按 Tab 锁定木桩，再按 W 走近");
        return TEXT("轻移鼠标转向，按 W 走近木桩");
    }
    if (G.Step==ELesson::Punch)
    {
        if (Distance>G.LessonDistance+.0001) return FString::Printf(TEXT("走回木桩前 %s 米内，再连打三拳"),*FString::SanitizeFloat(G.LessonDistance/100.));
        if (!S.Camera.Locked && (!S.InReach(S.Rules.Combo[FMath::Clamp(G.Punches,0,2)]) ||
            ((S.T-S.P).GetSafeNormal2D() | S.Aim())<.77))
            return TEXT("按 Tab 对准木桩，再点左键出拳");
        return TEXT("面向木桩，每拳命中后再点左键");
    }
    if (G.Step==ELesson::Retreat && !G.Dodged && S.Airborne) return TEXT("落地后补后闪");
    if (DisplayLesson(S)==ELesson::Punch)
        return TEXT("三拳命中，准备向后闪避");
    if (G.Step==ELesson::Retreat && !G.Dodged && !S.CanDodge())
    {
        if (S.Stage==EStage::Dodge) return TEXT("闪避中");
        return S.Stage==EStage::Ready || S.Stage==EStage::Recovery ?
            TEXT("等待闪避冷却结束，再补后闪") : TEXT("收招后补后闪");
    }
    if (G.Step==ELesson::Retreat || G.Step==ELesson::Pull)
    {
        const auto Advice=PullHint(S);
        if (Advice==EPullHint::Wait)
            return TEXT("等木桩到位，立刻按 2");
        // S follows the control axis. The lens and chest can both lag it.
        if (!S.Camera.Locked && (S.Aim() | (S.T-S.P).GetSafeNormal2D())<.77)
            return TEXT("转向木桩，或按 Tab 锁定");
        if (G.Step==ELesson::Retreat && !G.Dodged)
            return TEXT("按住 S 再按空格，向后闪避");
        if (G.RetreatBlocked && Distance<=S.Rules.PullStop+.000001)
            return S.Camera.Locked ? TEXT("身后受阻，按 A 或 D 绕开再后退") : TEXT("按 Tab 锁定，侧移绕开身后障碍");
        if (NeedsSideStep(S))
            return S.Camera.Locked ? TEXT("贴边了，按 A 或 D 绕到侧面再后退") :
                TEXT("按 Tab 锁定，用 A 或 D 绕到侧面");
        if (Advice==EPullHint::Near) return TEXT("按 S 退到 2.2 米外，再用吸掌");
        if (Advice==EPullHint::Far) return TEXT("靠近到 8 米内，再用吸掌");
        if (Advice==EPullHint::Aim) return TEXT("转向木桩，或按 Tab 锁定");
        if (Advice==EPullHint::Obstacle) return TEXT("牵引路径受阻，侧移绕开岩石");
        if (Advice==EPullHint::Busy) return S.Move==EMove::Pull && S.Stage==EStage::Windup ? TEXT("吸掌起手，保持朝向") : TEXT("等收招后再用吸掌");
        if (Advice==EPullHint::Cooldown) return TEXT("等待两招冷却结束");
        if (Advice==EPullHint::Qi)
            return FString::Printf(TEXT("等斗气回复到 %d，再连用两招"),int(S.Rules.PullCost+S.Rules.BurstCost));
        if (!S.Camera.Locked) return TEXT("按 Tab 对准木桩，按 1 牵引再接 2");
        return TEXT("按 1 拉近木桩，到位后立刻按 2");
    }
    if (G.Step==ELesson::Finish)
    {
        if (S.Following) return TEXT("保持朝向，等待八极崩命中");
        if (!RecommendBurst(S)) return FollowUp(S);
        return TEXT("趁木桩被牵引到身前，接上八极崩");
    }
    return TEXT("可继续练习，按 F5 重新教学");
}
}

void ATrainingHUD::BeginPlay()
{
    Super::BeginPlay();
    if (FPackageName::DoesPackageExist(TEXT("/Game/Doupo/UI/Training/T_TrainingAbilities")))
        Abilities = LoadObject<UTexture2D>(nullptr,TEXT("/Game/Doupo/UI/Training/T_TrainingAbilities.T_TrainingAbilities"));
    UE_LOG(LogTemp,Display,TEXT("M1Asset hud=%s"),*GetPathNameSafe(Abilities));
    if (!Abilities) UE_LOG(LogTemp,Warning,TEXT("M1HUD missing skill atlas, using key labels"));
}

void ATrainingHUD::DrawHUD()
{
    Super::DrawHUD();
    using namespace Doupo::Training;
    const auto* Pawn = Cast<ATrainingPawn>(GetOwningPawn());
    if (!Canvas || !Pawn) return;
    const FLoop& S = Pawn->GetLoop();
    const FGuide& G = S.Guide;
    const FTrainingLayout Layout(Canvas->SizeX,Canvas->SizeY);
    const float Scale = Layout.Scale;
    const bool Compact = Layout.Compact;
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
    if (!Pawn->IsReady())
    {
        Box(0,0,W,H,FLinearColor(.004f,.013f,.027f,1.f));
        Text(EntryMessage(Pawn->GetEntry()),W*.5f,H*.5f-14,Compact ? 17 : 22,Ivory,true);
        return;
    }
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
    Pawn->LogProjection();
    if (Pawn->HideOverlay) return;
    if (Pawn->Technical)
        Text(Pawn->TrialBody ? TEXT("青衣试穿  ·  临时材质") : TEXT("技术联调  ·  美术待接入"),W*.5f,5,15,Gold,true);
    const bool WideKeys = !Compact && W-533*Layout.Legend>556;
    if (!WideKeys)
    {
        Box(W-222,89,208,40,Ink);
        Text(S.Airborne ? TEXT("空中  ·  可出招") : TEXT("Ctrl  跳跃"),W-118,95,18,Jade,true);
    }
    const ELesson Display = DisplayLesson(S);
    const int Step = int(Display);
    const bool Free = G.Step==ELesson::Free, Complete = G.Step==ELesson::Complete;
    const bool Chain = S.ChainUntil>=0;
    const float Pulse = .5f+.5f*FMath::Sin(S.Real*6.0);
    const TCHAR* Titles[] = {TEXT("自由练习"),TEXT("走近木桩"),TEXT("连续出拳"),TEXT("闪避拉开"),
        TEXT("吸掌牵引"),TEXT("八极崩"),TEXT("修炼完成")};
    const float CountRoom = Display==ELesson::Punch ? FMath::Clamp((.5f-Scale)*420.f,0.f,55.f) : 0.f;
    const float End = Compact ? 405.f : (Free ? 342.f : 556.f+CountRoom);
    const float Base = Free ? 94.f : 146.f;
    Wash(0,26,End-200,Base,.86f,.81f);
    Wash(End-200,26,End,Base,.81f,0);
    Line(44,44,44,78,Gold);
    Diamond(44,61,13,Gold);
    Diamond(44,61,5,Jade);
    if (!Compact)
    {
        Text(TEXT("萧家后山"),72,44,26,Ivory);
        Line(198,48,198,74,Faint);
    }
    Text(Titles[Step],Compact ? 68 : 217,46,23,Complete ? Jade : Gold);
    if (!Free)
    {
        const bool Count = Display==ELesson::Punch;
        if (Count) Text(FString::Printf(TEXT("%d / 3"),G.Punches),Compact ? 202 : 362+CountRoom*.5f,47,21,Jade,true);
        const float StartX = Compact ? (Count ? 246 : 193) : (Count ? 412 : 356)+CountRoom;
        const float Spacing = Compact && W<740 ? 20 : 24;
        for (int I=1; I<=5; ++I)
        {
            const float X = StartX+(I-1)*Spacing;
            const bool Done = I<Step || Complete;
            const auto Tone = Done ? Jade : I==Step ? Gold : Faint;
            if (I>1) Line(X-Spacing+7,61,X-7,61,Faint);
            Diamond(X,61,6,Tone);
            if (Done) Box(X-2,59,4,4,Jade);
            if (I==Step) Diamond(X,61,8+Pulse*2,Gold);
        }
        Box(44,88,Compact ? 295 : 407,1,Faint);
        Box(44,88,80,1,Gold);
        Text(Objective(S),44,101,21,Ivory);
    }
    if (Compact)
    {
        Wash(W-394,27,W-330,88,0,.72f);
        Wash(W-330,27,W,88,.72f,.85f);
        Key(W-366,43,57,TEXT("Tab"),S.Camera.Locked);
        Text(S.Camera.Locked ? TEXT("解锁") : TEXT("锁定"),W-299,46,18,Ivory);
        Key(W-231,43,35,TEXT("H"));
        Text(Free ? TEXT("教学") : TEXT("自由"),W-185,46,18,Ivory);
        Key(W-119,43,43,TEXT("F5"));
        Text(TEXT("重来"),W-66,46,18,Ivory);
    }
    else
    {
        const float L = Layout.Legend;
        const float Edge = W-(WideKeys ? 521 : 368)*L;
        Wash(Edge-118*L,27,Edge,88,0,.72f);
        Wash(Edge,27,W,88,.72f,.85f);
        if (WideKeys)
        {
            Key(W-521*L,43,56*L,TEXT("Ctrl"),S.Airborne);
            Text(S.Airborne ? TEXT("空中") : TEXT("跳跃"),W-454*L,46,18,Jade);
        }
        Key(W-386*L,43,49*L,TEXT("Tab"),S.Camera.Locked);
        Text(S.Camera.Locked ? TEXT("解锁") : TEXT("锁定"),W-327*L,46,18,Ivory);
        Key(W-251*L,43,33*L,TEXT("H"));
        Text(Free ? TEXT("教学") : TEXT("自由练习"),W-207*L,46,18,Ivory);
        Key(W-112*L,43,38*L,TEXT("F5"));
        Text(TEXT("重来"),W-64*L,46,18,Ivory);
    }

    FVector2D Screen=FVector2D::ZeroVector;
    const bool Projected = PlayerOwner->ProjectWorldLocationToScreen(S.T+FVector(0,0,175),Screen,true);
    const bool InView = Projected && Screen.X>42*Scale && Screen.X<(W-42)*Scale &&
        Screen.Y>0 && Screen.Y<(H-130)*Scale;
    if (InView)
    {
        const float X = Screen.X/Scale;
        float Y = FMath::Max(60.f,float(Screen.Y/Scale));
        if (!S.Camera.Locked && S.Distance()<180.)
        {
            FVector2D Crown;
            if (PlayerOwner->ProjectWorldLocationToScreen(S.Feet()+FVector(0,0,185),Crown,true))
            {
                const float DX=FMath::Abs(float(Crown.X/Scale)-X);
                const float Avoid=1.f-FMath::SmoothStep(30.f,85.f,DX);
                const float Up=FMath::Clamp(Y-float(Crown.Y/Scale)+18.f,0.f,60.f);
                Y=FMath::Max(60.f,Y-Up*Avoid);
            }
        }
        const FLinearColor Mark = S.Camera.Locked ? Gold : Ivory;
        const bool Beside = Compact && !Free && X<477 && Y<176;
        float MarkX=X;
        FVector2D Chest;
        if (!Beside && S.Camera.Locked && S.Distance()<160. &&
            PlayerOwner->ProjectWorldLocationToScreen(S.Feet()+FVector(0,0,132),Chest,true))
        {
            const float DX=float(Chest.X/Scale)-X;
            const float Avoid=(1.f-FMath::SmoothStep(24.f,77.f,FMath::Abs(DX)))*
                (1.f-FMath::SmoothStep(110.f,200.f,FMath::Abs(float(Chest.Y/Scale)-Y)))*
                (1.f-FMath::SmoothStep(110.f,160.f,float(S.Distance())));
            MarkX=FMath::Min(X+30.f*Avoid,W-20.f);
        }
        if (S.Camera.Locked)
        {
            FVector2D Top;
            if (S.Distance()<160. && PlayerOwner->ProjectWorldLocationToScreen(S.T+FVector(0,0,160),Top,true))
            {
                const FVector2D Origin(MarkX,Y), PostTip=Top/Scale;
                if ((PostTip-Origin).Size()>13)
                {
                    const auto Start=Origin+(PostTip-Origin).GetSafeNormal()*10.;
                    Line(Start.X,Start.Y,PostTip.X,PostTip.Y,Mark,1.2f);
                }
            }
            Diamond(MarkX,Y,10,Mark);
            Box(MarkX-2,Y-2,4,4,Mark);
        }
        else { Line(X-7,Y-4,X,Y+2,Mark,2); Line(X+7,Y-4,X,Y+2,Mark,2); }
        const float RangeX=Beside ? FMath::Min(X+65,W-46) : MarkX;
        const float RangeY=Beside ? FMath::Max(Y-11,139.f) : Y-41;
        Text(RangeLabel(S),RangeX,RangeY,19,Mark,true);
    }
    else
    {
        const bool Right=FMath::FindDeltaAngleDegrees(S.Camera.Angles.Yaw,(S.T-S.P).Rotation().Yaw)>0;
        const auto Arrow=EdgeDirection(Projected,Screen/Scale,W,H,Right);
        const bool Vertical=Arrow.Y!=0.;
        const float X=Vertical ? FMath::Clamp(float(Screen.X/Scale),92.f,W-92.f) : Arrow.X>0 ? W-26 : 26;
        const float Y=Vertical ? (Arrow.Y>0 ? H-(Compact ? 226 : 171) : Compact ? 204 : 158) : H*.47f;
        if (Vertical)
        {
            Wash(X-76,Y-24,X,Y+24,0,.83f);
            Wash(X,Y-24,X+76,Y+24,.83f,0);
            Line(X-42,Y+7*Arrow.Y,X-52,Y-4*Arrow.Y,Gold,2);
            Line(X-42,Y+7*Arrow.Y,X-32,Y-4*Arrow.Y,Gold,2);
            Text(TEXT("木桩"),X+9,Y-12,19,Ivory,true);
        }
        else
        {
            if (Arrow.X>0) Wash(X-136,Y-23,W,Y+23,0,.83f);
            else Wash(0,Y-23,X+136,Y+23,.83f,0);
            Line(X,Y,X-10*Arrow.X,Y+11,Gold,2);
            Line(X,Y,X-10*Arrow.X,Y-11,Gold,2);
            Text(TEXT("木桩"),X-46*Arrow.X,Y-12,19,Ivory,true);
        }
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

    const float Foot = H-(Compact ? 71 : 84);
    const float Bar = Compact ? 178 : 293, Start = Compact ? 23 : 42;
    const float Edge = Start+Bar-28;
    Wash(0,Foot-51,Edge,Foot+52,.89f,.79f);
    Wash(Edge,Foot-51,Edge+(Compact ? 56 : 111),Foot+52,.79f,0);
    Text(Compact ? TEXT("斗气") : TEXT("斗 气"),Start-1,Foot-40,21,Jade);
    Text(FString::Printf(TEXT("%d / %d"),FMath::FloorToInt(S.Qi+.0001),int(S.Rules.QiMax)),
        Compact ? 86 : 117,Foot-39,20,Ivory);
    Box(Start,Foot-3,Bar,9,Faint);
    const float Fraction = FMath::Clamp(S.Qi/S.Rules.QiMax,0.,1.);
    Box(Start,Foot-3,Bar*Fraction,9,Jade);
    Box(Start,Foot-4,Bar*Fraction,1,Ivory);
    for (int I=1; I<10; ++I) Box(Start-1+I*Bar*.1f,Foot-4,2,10,Ink);
    Diamond(Start-7,Foot+1,6,Gold);
    Diamond(Start+Bar+6,Foot+1,6,Gold);
    const FString Stats = Compact ? FString::Printf(TEXT("命中%d · 伤害%d"),S.Hits,S.Damage) :
        FString::Printf(TEXT("命中  %d    ·    伤害  %d"),S.Hits,S.Damage);
    Text(Stats,Start,Foot+16,17,Dim);

    // Keep the timed follow-up, hints and normal controls in a single safe area.
    const float Center = W/2-(Compact ? 14 : 0);
    const float HintY = Compact && W<790 ? Foot-79 : Foot;
    const float Span = Compact ? 183 : 248;
    Wash(Center-Span,HintY-28,Center-140,HintY+34,0,.82f);
    Wash(Center-140,HintY-28,Center+140,HintY+34,.82f,.82f);
    Wash(Center+140,HintY-28,Center+Span,HintY+34,.82f,0);
    if (Chain)
    {
        const float Window = S.Rules.Pull.Active+S.Rules.Pull.Recovery+.55;
        const float Remaining = FMath::Clamp((S.ChainUntil-S.Clock)/Window,0.,1.);
        const bool Reachable = RecommendBurst(S);
        Text(FollowUp(S),Center,HintY-15,Reachable ? 24 : 20,Reachable ? Gold : Ivory,true);
        Box(Center-116,HintY+23,232,3,Faint);
        Box(Center-116,HintY+23,232*Remaining,3,Reachable ? Gold : Dim);
    }
    else if (!G.Hint.IsEmpty())
    {
        const bool ShowDodge = G.HintEvent=="MissedDodge" && RecommendDodge(S);
        Text(G.Hint,Center-(ShowDodge ? 36 : 0),HintY-11,ShowDodge ? 18 : 21,Complete ? Jade : Ivory,true);
        if (ShowDodge) Key(Center+99,HintY-12,61,TEXT("空格"),true);
    }
    else
    {
        Key(Center-136,HintY-12,61,TEXT("左键"),G.Step==ELesson::Punch);
        Text(TEXT("出拳"),Center-63,HintY-9,19,Ivory);
        if (S.Airborne)
            Text(TEXT("落地后可闪避"),Center+15,HintY-9,19,Ivory);
        else
        {
            Key(Center+15,HintY-12,61,TEXT("空格"),RecommendDodge(S));
            Text(S.DodgeCD>0 ? FString::Printf(TEXT("%.1f 秒"),FMath::CeilToInt(S.DodgeCD*10)/10.) :
                FString(TEXT("闪避")),Center+88,HintY-9,19,S.DodgeCD>0 ? Gold : Ivory);
        }
    }

    auto Ability = [&](int Index,float X,const TCHAR* Title,double CD,double Total,double Cost)
    {
        const bool Ready = CD<=1.e-6 && S.Qi+1.e-6>=Cost;
        const bool Emphasize = Ready && (Index==1 ? RecommendBurst(S) : RecommendPull(S));
        const float R = (Emphasize ? 53+Pulse*2 : 50)*(Compact ? .65f : 1.f);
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
        if (Compact)
        {
            Key(X-53,Foot+3,31,Index==0 ? TEXT("1") : TEXT("2"),Emphasize);
            const FString Label = S.Qi+1.e-6<Cost && CD<=1.e-6 ?
                FString::Printf(TEXT("%s缺气"),Title) : FString::Printf(TEXT("%s %d"),Title,int(Cost));
            Text(Label,X,Foot+35,17,Ready ? Tone : Dim,true);
            return;
        }
        Key(X-48,Foot+18,31,Index==0 ? TEXT("1") : TEXT("2"),Emphasize);
        Text(Title,X+57,Foot-29,22,Emphasize ? Tone : Ivory);
        const bool Short = Scale<.525f;
        const FString CostText = Short ? FString::Printf(TEXT("耗 %d"),int(Cost)) :
            FString::Printf(TEXT("消耗 %d"),int(Cost));
        Text(S.Qi+1.e-6<Cost && CD<=1.e-6 ? FString(Short ? TEXT("缺气") : TEXT("斗气不足")) :
            CostText,X+57,Foot+8,17,Ready ? Tone : Dim);
    };
    const float Skills = W-(Compact ? 237 : 380);
    Wash(Skills-(Compact ? 52 : 113),Foot-51,Skills,Foot+52,0,.81f);
    Wash(Skills,Foot-51,W,Foot+52,.81f,.86f);
    Ability(0,W-(Compact ? 191 : 350),TEXT("吸掌"),S.PullCD,S.Rules.PullCooldown,S.Rules.PullCost);
    Ability(1,W-(Compact ? 63 : 161),TEXT("八极崩"),S.BurstCD,S.Rules.BurstCooldown,S.Rules.BurstCost);
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingPrompts,"Doupo.M1.Prompts",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingPrompts::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    for (auto Error : {ETrainingEntry::Configuration,ETrainingEntry::Court,ETrainingEntry::Character,
        ETrainingEntry::Effects,ETrainingEntry::StreamTimeout,ETrainingEntry::Materials})
        TestTrue(TEXT("Loading failures explain recovery"),FString(EntryMessage(Error)).Contains(TEXT("重开")));
    TestTrue(TEXT("Only ready hides the entry notice"),
        !*EntryMessage(ETrainingEntry::Ready) && *EntryMessage(ETrainingEntry::Loading));
    for (auto Size : {FIntPoint(480,270), FIntPoint(512,320), FIntPoint(656,430),
                      FIntPoint(854,480), FIntPoint(1280,720), FIntPoint(1920,1080)})
    {
        const FTrainingLayout Layout(Size.X,Size.Y);
        const float Glyph = FMath::Max(8,FMath::RoundToInt(18*Layout.Scale*.77f))*(4.f/3.f);
        TestTrue(TEXT("Four CJK characters plus clearance before F5"),
            95*Layout.Scale*Layout.Legend>=4*Glyph+6.f);
        TestTrue(TEXT("Left title clears right controls"),
            Layout.Scale*(556+386*Layout.Legend)<Size.X);
    }
    TestTrue(TEXT("Tiny editor panes use a dedicated header and skill layout"),
        FTrainingLayout(320,220).Compact && FTrainingLayout(401,260).Compact && !FTrainingLayout(480,270).Compact);
    TestEqual(TEXT("Reference layout is unchanged"),FTrainingLayout(1440,810).Scale,1.f);
    for (double W : {789.,1280.})
    {
        TestTrue(TEXT("Above remains up across yaw zero"),EdgeDirection(true,{W*.5-37,-10},W,550,true).Y==-1 &&
            EdgeDirection(true,{W*.5+37,-10},W,550,false).Y==-1);
        TestTrue(TEXT("Below usable frame"),EdgeDirection(true,{W*.5,450},W,550,false).Y==1);
        TestTrue(TEXT("Front side and rear turn"),EdgeDirection(true,{W+5,110},W,550,false).X==1 &&
            EdgeDirection(false,{},W,550,false).X==-1);
    }
    FLoop S;
    FString Error;
    if (!S.Initialize(Error)) { AddError(Error); return false; }
    for (const int Hz : {30,60,120})
    {
        const double Dt = 1./Hz;
        auto Play = [&](double Seconds,FInput In = {})
        {
            while (Seconds>1.e-8)
            {
                const double Span = FMath::Min(Seconds,Dt);
                S.Advance(In,Span);
                Seconds -= Span;
                In = {In.Forward,In.Right};
            }
        };
        FInput Pull, Burst, Back, Punch, Approach, Orbit, Dodge;
        Pull.Attack = EMove::Pull;
        Burst.Attack = EMove::Burst;
        Punch.Attack = EMove::Punch1;
        Back.Forward = Dodge.Forward = -1;
        Dodge.Dodge = Approach.Lock = true;
        Approach.Forward = Orbit.Right = 1;
        S.Reset();
        Play(1.,Approach);
        Play(.64,Punch); Play(.68,Punch); Play(1.1,Punch);
        Play(.72,Back);
        Play(.45,Pull);
        TestTrue(TEXT("Early Pull cannot simultaneously request a dodge and Burst"),
            S.Guide.Step==ELesson::Retreat && S.ChainUntil>=0 && RecommendBurst(S) &&
            !Objective(S).Contains(TEXT("空格")) && Objective(S).Contains(TEXT("缺后闪")));
        Play(Dt,Burst);
        for (int N=0; !S.Chains && N<Hz; ++N) Play(Dt);
        TestTrue(TEXT("No Space prompt during an early Burst hit"),
            S.Stage==EStage::Active && !RecommendDodge(S) && Objective(S).Contains(TEXT("收招后")));
        FLoop Previous=S;
        for (int N=0; !S.CanDodge() && N<Hz; ++N) { Previous=S; Play(Dt); }
        TestTrue(TEXT("Exact HUD edge for the missed dodge"),
            !RecommendDodge(Previous) && !Objective(Previous).Contains(TEXT("空格")) &&
            S.Stage==EStage::Recovery && RecommendDodge(S) && Objective(S).Contains(TEXT("空格")));
        Previous.Advance(Dodge,Dt);
        FLoop Accepted=S;
        Accepted.Advance(Dodge,Dt);
        TestTrue(TEXT("Last active edge rejected without buffering, first recovery edge accepted"),
            Previous.Stage==EStage::Recovery && Previous.DodgeCD==0 && Previous.Buffer==EMove::Idle &&
            Previous.Events.ContainsByPredicate([](const FCue& C){ return C.Kind=="DodgeDenied"; }) &&
            Accepted.Stage==EStage::Dodge && Accepted.DodgeCD>0);
        TestTrue(TEXT("Do not ask for another dodge during the retreat"),
            !RecommendDodge(Accepted) && Objective(Accepted)==TEXT("闪避中"));
        Previous.Advance({},Dt);
        TestTrue(TEXT("Rejected dodge cannot fire later"),Previous.Stage!=EStage::Dodge && Previous.Guide.Hint.IsEmpty());
        FLoop Blocked=S;
        Blocked.DodgeCD=.2;
        TestTrue(TEXT("Cooldown suppresses Space"),!RecommendDodge(Blocked) && Objective(Blocked).Contains(TEXT("冷却")));
        Blocked=S;
        Blocked.Airborne=true;
        TestTrue(TEXT("Air suppresses Space"),!RecommendDodge(Blocked) && Objective(Blocked).Contains(TEXT("落地")));
        UE_LOG(LogTemp,Display,TEXT("M1DodgeGate hz=%d recovery=%.6f activeDenied=%d firstAccepted=%d"),
            Hz,S.Real,Previous.DodgeCD==0,Accepted.Stage==EStage::Dodge);
        TestTrue(TEXT("Early chain names the missing tutorial step"),
            S.Chains==1 && S.Guide.Step==ELesson::Retreat && !S.Guide.Dodged &&
            S.Guide.Hint.Contains(TEXT("教学还缺后闪")));
        Play(.6);
        Play(Dt,Dodge); Play(8.);
        TestTrue(TEXT("Complete the missing dodge without F5"),RecommendPull(S));
        Play(.45,Pull); Play(.6,Burst);
        TestTrue(TEXT("Only the second chain completes the tutorial"),
            S.Chains==2 && S.Guide.Step==ELesson::Complete);
        // Repeat the real tutorial without F5. A ready skill can still be
        // the wrong recommendation. Near pays the cost but never arrives.
        S.Reset();
        Play(1.,Approach);
        Play(.64,Punch); Play(.68,Punch); Play(1.1,Punch);
        Play(Dt,Dodge); Play(.4);
        TestTrue(TEXT("B8 valid retreat recommends pull"),RecommendPull(S));
        Play(.10,Pull);
        TestTrue(TEXT("B8 valid windup"),PullHint(S)==EPullHint::Busy && !Objective(S).Contains(TEXT("到位")));
        Play(.12);
        TestTrue(TEXT("B8 normal travel is not a skipped lesson"),
            S.Stage==EStage::Travel && S.Guide.Step==ELesson::Pull && PullHint(S)==EPullHint::Wait &&
            Objective(S).Contains(TEXT("等木桩到位")) && !RecommendBurst(S));
        Play(.10);
        TestTrue(TEXT("B8 normal arrival opens the next lesson"),
            S.ChainUntil>=0 && S.Guide.Step==ELesson::Finish && RecommendBurst(S) &&
            Objective(S).Contains(TEXT("接上八极崩")));
        const auto AtPost=S;
        Play(.18,Burst);
        TestTrue(TEXT("B8 wait for the queued finisher"),S.Following &&
            Objective(S).Contains(TEXT("等待八极崩命中")) && !RecommendBurst(S));
        Play(.6);
        TestTrue(TEXT("B8 normal finisher completes all steps"),S.Chains==1 && S.Guide.Step==ELesson::Complete);
        S=AtPost;
        Play(1.4);
        TestTrue(TEXT("B8 without 2 the window closes"),S.ChainUntil<0 && !RecommendBurst(S) &&
            S.Guide.Step==ELesson::Pull && S.Guide.Hint.Contains(TEXT("接招时间已过")));
        Play(4.38);
        TestTrue(TEXT("B8 expired near post"),S.Guide.Step==ELesson::Pull && S.PullCD==0 &&
            !RecommendPull(S) && Objective(S).Contains(TEXT("按 S")));
        const auto Expired=S;
        FInput Toggle; Toggle.Mode=true;
        Play(Dt,Toggle); Play(Dt,Pull);
        TestTrue(TEXT("H keeps near pull available"),S.Guide.Step==ELesson::Free && S.Move==EMove::Pull && S.PullCD>0);
        S=Expired;
        const int Hits=S.Hits;
        Play(.1,Pull);
        TestTrue(TEXT("B8 near windup no promise"),!Objective(S).Contains(TEXT("到位")) && !RecommendPull(S));
        Play(.7);
        TestTrue(TEXT("B8 near is paid hit without arrival"),S.PullCD>0 && S.Hits==Hits+1 &&
            S.ChainUntil<0 && S.Guide.Step==ELesson::Pull);
        Play(.2,Back);
        TestTrue(TEXT("B8 stop asking for distance after moving"),S.Guide.Hint.IsEmpty() && Objective(S).Contains(TEXT("冷却")));
        TestFalse(TEXT("B8 wait cooldown"),RecommendPull(S));
        Play(5.2);
        TestTrue(TEXT("B8 reopen"),RecommendPull(S));
        const auto Good=S;
        S.Qi=S.Rules.PullCost;
        TestFalse(TEXT("B8 reserve burst cost"),RecommendPull(S));
        S=Good; S.Camera.Locked=false; S.Camera.Yaw=90.;
        TestFalse(TEXT("B8 off axis"),RecommendPull(S));
        S=Good; S.T={75,-530,0}; S.P={75,20,0};
        TestTrue(TEXT("B8 rope path grazes rock"),PullHint(S)==EPullHint::Obstacle && !RecommendPull(S));
        S=Good; S.T={-50,-530,0}; S.P={-50,20,0};
        TestFalse(TEXT("B8 blocked sight"),RecommendPull(S));
        S=Good; S.P={0,400,0};
        for (int D : {220,221,800,801})
        {
            S.T={0,400.-D,0};
            if (D>=800) { S.P.X=115; S.T.X=115; }
            TestEqual(*FString::Printf(TEXT("B8 distance %d highlight"),D),RecommendPull(S),D==221 || D==800);
            UE_LOG(LogTemp,Display,TEXT("M1PullBoundary hz=%d d=%d hint=%d recommended=%d"),Hz,D,int(PullHint(S)),RecommendPull(S));
        }
        S=Good; Play(.6,Pull);
        TestTrue(TEXT("B8 arrived"),RecommendBurst(S));
        const auto Arrived=S;
        S.Qi=0; TestFalse(TEXT("B8 no gold without qi"),RecommendBurst(S));
        S=Arrived; S.BurstCD=.01; TestFalse(TEXT("B8 no gold on cooldown"),RecommendBurst(S));
        Play(.05);
        TestTrue(TEXT("B8 cooldown ends within chain"),RecommendBurst(S));
        S=Arrived; S.Qi=29;
        TestFalse(TEXT("B8 29 is short"),RecommendBurst(S));
        S.Qi=30;
        TestTrue(TEXT("B8 30 is enough"),RecommendBurst(S));
        S=Arrived; S.BurstCD=1.1; Play(1.25);
        TestFalse(TEXT("B8 no highlight outside window"),RecommendBurst(S));
        S=Arrived; Play(.85,Burst);
        TestTrue(TEXT("B8 retry complete"),S.Guide.Step==ELesson::Complete && S.Chains==1);
        UE_LOG(LogTemp,Display,TEXT("M1RetryNear hz=%d expired=%.3f nearHits=%d retry=%.3f chains=%d"),
            Hz,Expired.Distance(),Hits+1,Good.Distance(),S.Chains);
        for (const bool Trap : {false,true})
        {
            S.Reset();
            Play(1.,Approach);
            Play(.64,Punch);
            Play(.68,Punch);
            Play(1.1,Punch);
            TestTrue(TEXT("B8 real three hits"),S.Guide.Step==ELesson::Retreat);
            if (Trap) Play(.40,Orbit);
            Play(10.,Dodge);
            UE_LOG(LogTemp,Display,TEXT("M1Escape hz=%d trapped=%d x=%.3f y=%.3f d=%.3f prompt=%s"),
                Hz,Trap,S.P.X,S.P.Y,S.Distance(),*Objective(S));
            if (Trap)
            {
                TestTrue(TEXT("B8 rock warning survives hint expiry"),S.Distance()<220 && Objective(S).Contains(TEXT("绕")));
                const FLoop Trapped = S;
                for (int Side : {-1,1})
                {
                    S=Trapped;
                    FInput Step;
                    Step.Right=Side;
                    Play(.1,Step);
                    Play(.3,Back);
                    UE_LOG(LogTemp,Display,TEXT("M1Reblock hz=%d side=%d d=%.3f hint=%s"),Hz,Side,S.Distance(),*Objective(S));
                    if (Side<0) TestTrue(TEXT("B8 trapped again"),S.Distance()<220 && Objective(S).Contains(TEXT("绕")));
                    else TestTrue(TEXT("B8 short right escapes"),S.Distance()>220 && S.Guide.Step==ELesson::Pull);
                }
                S=Trapped;
                Play(.45,Orbit);
                Play(.65,Back);
            }
            else TestFalse(TEXT("B8 straight retreat clear"),Objective(S).Contains(TEXT("绕")));
            TestTrue(TEXT("B8 escaped to pulling range"),S.Distance()>220 && S.Guide.Step==ELesson::Pull);
            Play(.62,Pull);
            Play(.8,Burst);
            TestTrue(TEXT("B8 continue in same round"),S.Chains==1 && S.Guide.Step==ELesson::Complete);
        }
        for (const bool Retreat : {true,false})
        {
            S.Reset();
            Play(.2,Pull);
            Play(.9,Retreat ? Back : FInput{});
            const FString Hint = FollowUp(S);
            const double Range = S.Distance();
            TestTrue(TEXT("B5 only recommend reachable burst"),Hint.Contains(TEXT("按 2"))!=Retreat);
            Play(.75,Burst);
            UE_LOG(LogTemp,Display,TEXT("M1ReachCase hz=%d retreat=%d before=%.2f after=%.2f damage=%d chain=%d qi=%.4f cd=%.4f prompt=%s"),
                Hz,Retreat,Range,S.Distance(),S.Damage,S.Chains,S.Qi,S.BurstCD,*Hint);
            if (Retreat) TestTrue(TEXT("B5 missed finisher explains miss"),S.Guide.Reason==EChainBreak::Miss && S.Guide.Hint.Contains(TEXT("挥空")));
            TestTrue(TEXT("B5 do not change cost, damage or chain"),S.Damage==(Retreat ? 30 : 85) && S.Chains==int(!Retreat) && S.BurstCD>0);
        }
        S.Reset();
        Play(.65,Pull);
        FInput TurnAway;
        TurnAway.Yaw = 180;
        Play(.15,TurnAway);
        TestTrue(TEXT("B5 reversed follow up asks for aim"),FString(FollowUp(S)).Contains(TEXT("转向")));
        S.Reset();
        Play(Hz==30 ? 41./30 : 1.35,Pull);
        Play(.60,Burst);
        UE_LOG(LogTemp,Display,TEXT("M1Late hz=%d damage=%d chain=%d hint=%s"),Hz,S.Damage,S.Chains,*S.Guide.Hint);
        TestTrue(TEXT("B5 late hit keeps reason"),S.Damage==85 && S.Chains==0 && S.Guide.Hint.Contains(TEXT("已过")));
        Play(.55);
        Play(.01,Punch);
        TestTrue(TEXT("B5 new action replaces old explanation"),S.Guide.Hint.IsEmpty());
        for (int Kind=0; Kind<3; ++Kind)
        {
            S.Reset();
            FInput Cut;
            Cut.Jump = Kind==0;
            Cut.Dodge = Kind==1;
            if (Kind==2) Cut.Attack = EMove::Punch1;
            Play(Kind==1 ? .60 : .90,Pull);
            Play(.10,Cut);
            if (Kind!=2) Play(.65,Burst);
            UE_LOG(LogTemp,Display,TEXT("M1Interrupt hz=%d kind=%d chain=%d last=%s hint=%s"),
                Hz,Kind,S.Chains,Name(S.Move),*S.Guide.Hint);
            TestTrue(TEXT("B5 active interruption is not timeout"),S.Chains==0 && S.Guide.Reason==EChainBreak::Action &&
                S.Guide.Hint.Contains(TEXT("中断")) && !S.Guide.Hint.Contains(TEXT("已过")));
            if (Kind!=2) TestTrue(TEXT("B5 actual burst after cut"),S.Move==EMove::Burst);
            FInput Clear;
            Clear.Mode = Kind==0;
            Clear.Reset = !Clear.Mode;
            Play(Dt,Clear);
            TestTrue(TEXT("B5 H/F5 clear reason"),S.Guide.Hint.IsEmpty() && S.Guide.Reason==EChainBreak::None);
            if (Clear.Mode) Play(Dt,Clear);
        }
    }
    S.Reset();
    struct FRangeCase { double Cm; const TCHAR* Expected; };
    const FRangeCase Labels[] = {
        {108,TEXT("1.1 米")}, {550,TEXT("5.5 米")},
        {139,TEXT("1.39 米")}, {140,TEXT("1.40 米")}, {140.05,TEXT("1.41 米")},
        {141,TEXT("1.41 米")}, {144.9,TEXT("1.45 米")},
        {219,TEXT("2.19 米")}, {220,TEXT("2.20 米")}, {220.05,TEXT("2.21 米")},
        {221,TEXT("2.21 米")}, {224.9,TEXT("2.25 米")},
        {799,TEXT("7.99 米")}, {800,TEXT("8.00 米")}, {800.05,TEXT("8.01 米")},
        {801,TEXT("8.01 米")}, {804.9,TEXT("8.05 米")}
    };
    for (const auto& Label : Labels)
    {
        S.T.Y = S.P.Y-Label.Cm;
        TestEqual(FString::Printf(TEXT("Range at %.2f cm"),Label.Cm),RangeLabel(S),FString(Label.Expected));
    }
    S.Reset();
    FInput LockWalk;
    LockWalk.Lock = true;
    LockWalk.Forward = 1;
    S.Advance(LockWalk,1.);
    FInput H;
    H.Mode = true;
    const FVector Before = S.P;
    S.Advance(H,1./60);
    S.Advance(H,1./60);
    TestTrue(TEXT("Locked H H still requires new movement"),
        S.Guide.Step==ELesson::Approach && S.Camera.Locked && S.P==Before && !S.Guide.Walked &&
        Objective(S).Contains(TEXT("侧移")) && !Objective(S).Contains(TEXT("Tab")));
    FInput Left;
    Left.Right = -1;
    S.Advance(Left,1./60);
    TestTrue(TEXT("Locked side step returns to punches without toggling lock"),
        S.Guide.Step==ELesson::Punch && S.Camera.Locked && S.P!=Before && !Objective(S).Contains(TEXT("Tab")));
    S.Reset();
    S.Guide.Step = ELesson::Pull;
    FInput Cast;
    Cast.Lock = true;
    Cast.Attack = EMove::Pull;
    S.Advance(Cast,.63);
    TestTrue(TEXT("Arrived at 220"),S.Guide.Step==ELesson::Finish && FMath::IsNearlyEqual(S.Distance(),220.,.001));
    FInput Turn;
    Turn.Lock = true;
    Turn.Yaw = 180;
    S.Advance(Turn,1.25);
    TestTrue(TEXT("Unlock and reverse camera before expiry requires aim before S"),
        !S.Camera.Locked && S.Guide.Step==ELesson::Pull && Objective(S).Contains(TEXT("Tab")) &&
        !Objective(S).Contains(TEXT("按 S")) && (S.Facing | (S.T-S.P))>0);
    FInput Back;
    Back.Forward = -1;
    FLoop Wrong = S;
    Wrong.Advance(Back,.05);
    TestTrue(TEXT("Counterexample actually approaches the post"),Wrong.Distance()<220);
    S.Facing = -S.Facing;
    Turn.Yaw = 0;
    S.Advance(Turn,.001);
    TestTrue(TEXT("Lock uses target even during camera recenter"),Objective(S).Contains(TEXT("按 S")));
    S.Advance(Back,.05);
    TestTrue(TEXT("Recommended input opens distance"),S.Distance()>220);
    S.Reset();
    S.Guide.Step = ELesson::Punch;
    S.T.Y = S.P.Y-141;
    TestTrue(TEXT("Outside first punch"),Objective(S).Contains(TEXT("走回")));
    S.Guide.Step = ELesson::Pull;
    S.Camera.Locked = true;
    S.T.Y = S.P.Y-221;
    TestTrue(TEXT("Just outside pull stop"),Objective(S).Contains(TEXT("按 1")));
    S.T.Y = S.P.Y-801;
    TestTrue(TEXT("Outside pull reach"),Objective(S).Contains(TEXT("靠近")));
    S.Reset();
    FInput Input;
    Input.Yaw = 15;
    S.Advance(Input,1./60);
    TestTrue(TEXT("Warn when walking forward misses the target"),Objective(S).Contains(TEXT("Tab")));
    S.Reset();
    Input = {};
    Input.Mode = true;
    Input.Forward = 1;
    S.Advance(Input,1.);
    Input.Forward = 0;
    Input.Yaw = 1;
    S.Advance(Input,1./60);
    TestTrue(TEXT("Re-entering while already close offers a side step"),
        S.Guide.Step==ELesson::Approach && Objective(S).Contains(TEXT("侧移")));
    S.Reset();
    Input = {};
    Input.Attack = EMove::Burst;
    S.Advance(Input,1.20);
    Input.Attack = EMove::Pull;
    S.Advance(Input,.40);
    TestTrue(TEXT("A pull with no burst available must explain cooldown"),
        S.ChainUntil>S.Clock && FString(FollowUp(S)).Contains(TEXT("冷却")));
    S.BurstCD = 0;
    TestTrue(TEXT("No energy, no burst prompt"),FString(FollowUp(S)).Contains(TEXT("不足")));
    S.Qi = S.Rules.BurstCost;
    TestTrue(TEXT("The exact cost enables the follow-up"),FString(FollowUp(S)).Contains(TEXT("按 2")));
    S.Guide.Step = ELesson::Pull;
    S.Move = EMove::Idle;
    S.P = FVector(0,560,0);
    S.T = FVector(0,340,0);
    TestTrue(TEXT("Pinned at the rim"),NeedsSideStep(S) && Objective(S).Contains(TEXT("侧面")));
    S.Reset();
    S.Guide.Step = ELesson::Retreat;
    S.Guide.Punches = 3;
    S.Move = EMove::Punch3;
    S.Stage = EStage::Active;
    TestTrue(TEXT("The third impact completes the punch counter under the punch title"),
        DisplayLesson(S)==ELesson::Punch && Objective(S).Contains(TEXT("三拳命中")));
    S.Stage = EStage::Recovery;
    TestTrue(TEXT("Drop the counter as soon as the dodge can start"),
        DisplayLesson(S)==ELesson::Retreat && Objective(S).Contains(TEXT("空格")));
    S.Guide.Dodged = true;
    S.Guide.Step = ELesson::Pull;
    S.Stage = EStage::Active;
    TestTrue(TEXT("A later free punch never reopens the punch tutorial"),
        DisplayLesson(S)==ELesson::Pull);
    return true;
}
#endif
