#pragma once
#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

// QY_01 FitB_v01. Call on the game thread after the current pose has been finalized.
namespace QYFitB
{
inline double Ramp(double A,double B,double X)
{
    const double T = FMath::Clamp((X-A)/(B-A),0.,1.);
    return T*T*(3.-2.*T);
}

inline bool Weights(const USkeletalMeshComponent& Body,TMap<FName,float>& Out)
{
    Out.Reset();
    const USkeletalMesh* Asset = Body.GetSkeletalMeshAsset();
    if (!Asset || !Asset->FindMorphTarget(TEXT("Lift20_L"))) return false;
    const auto& Ref = Asset->GetRefSkeleton();
    const auto& Bones = Body.GetComponentSpaceTransforms();
    if (Ref.GetNum()!=22 || Bones.Num()!=22) return false;
    FTransform Rest[22],Delta[22];
    for (int32 I=0; I<22; ++I)
    {
        const int32 Parent = Ref.GetParentIndex(I);
        Rest[I] = Ref.GetRefBonePose()[I];
        if (Parent>=0) Rest[I] = Rest[I]*Rest[Parent];
        Delta[I] = Rest[I].Inverse()*Bones[I];
    }
    const int32 Hip = Ref.FindBoneIndex(TEXT("pelvis"));
    const int32 Left = Ref.FindBoneIndex(TEXT("thigh_l"));
    const int32 Right = Ref.FindBoneIndex(TEXT("thigh_r"));
    const int32 Wrist = Ref.FindBoneIndex(TEXT("hand_l"));
    const int32 Chest = Ref.FindBoneIndex(TEXT("spine_02"));
    const int32 Head = Ref.FindBoneIndex(TEXT("head"));
    if (Hip<0 || Left<0 || Right<0 || Wrist<0 || Chest<0 || Head<0) return false;
    const FVector Hand = Delta[Hip].InverseTransformPosition(Bones[Wrist].GetLocation())*10.;
    const FVector V = Delta[Chest].InverseTransformVectorNoScale(Delta[Head].TransformVectorNoScale(FVector::ForwardVector));
    const double Yaw = FMath::RadiansToDegrees(FMath::Atan2(-V.Y,V.X));
    const double Down = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(-V.Z,-1.,1.)));
    Out.Reserve(28);
    Out.Add(TEXT("Collar_L"),float(Ramp(30,45,Yaw)*Ramp(0,18,Down)));
    Out.Add(TEXT("CollarFront"),float(FMath::Max(Ramp(0,15,Down),Ramp(8,40,FMath::Abs(Yaw)))));
    Out.Add(TEXT("CollarRear"),float(FMath::Max(Ramp(0,-12,Down),Ramp(10,42,FMath::Abs(Yaw)))));
    Out.Add(TEXT("Pass_L"),float(Ramp(1200,1080,Hand.Z)*Ramp(100,176,Hand.X)*Ramp(308,260,Hand.X)*Ramp(275,176,-Hand.Y)));
    static const FName Keys[2][11] = {
        {TEXT("Lift20_L"),TEXT("Lift40_L"),TEXT("Lift60_L"),TEXT("Lift80_L"),TEXT("Lift100_L"),
         TEXT("Back25_L"),TEXT("Back50_L"),TEXT("Spread_L"),TEXT("Arc25_L"),TEXT("Arc50_L"),TEXT("Arc75_L")},
        {TEXT("Lift20_R"),TEXT("Lift40_R"),TEXT("Lift60_R"),TEXT("Lift80_R"),TEXT("Lift100_R"),
         TEXT("Back25_R"),TEXT("Back50_R"),TEXT("Spread_R"),TEXT("Arc25_R"),TEXT("Arc50_R"),TEXT("Arc75_R")}
    };
    for (int32 S=0; S<2; ++S)
    {
        const FVector D = Delta[Hip].InverseTransformVectorNoScale(
            Delta[S ? Right : Left].TransformVectorNoScale(FVector::DownVector));
        const double Tilt = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(D.X,-D.Z)),-50.,100.);
        if (!S)
        {
            Out.Add(TEXT("HemDrop"),float(Ramp(42,76,Tilt)*Ramp(.03,.19,-D.Y)));
            Out.Add(TEXT("HemFold"),float(Ramp(86,96,Tilt)));
        }
        auto Hat = [](double U,int32 J){ return float(FMath::Max(0.,1.-FMath::Abs(U-J))); };
        for (int32 J=0; J<5; ++J) Out.Add(Keys[S][J],Hat(Tilt/20.,J+1));
        for (int32 J=0; J<2; ++J) Out.Add(Keys[S][5+J],Hat(-Tilt/25.,J+1));
        Out.Add(Keys[S][7],float(FMath::Clamp(S ? (D.Y+.04)/.43 : (-D.Y-.085)/.43,0.,1.)));
        const double Grip = FMath::Clamp(double(Body.GetMorphTarget(S ? TEXT("Fist_R") : TEXT("Fist_L"))),0.,1.);
        for (int32 J=0; J<3; ++J) Out.Add(Keys[S][8+J],Hat(Grip*4.,J+1));
    }
    return true;
}

inline bool Apply(USkeletalMeshComponent& Body)
{
    check(IsInGameThread());
    TMap<FName,float> Curves;
    if (!Weights(Body,Curves)) return false;
    Body.ApplyAnimationCurvesToComponent(nullptr,&Curves);
    Body.MarkRenderDynamicDataDirty();
    return true;
}
}
