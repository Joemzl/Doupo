#pragma once

#include "CoreMinimal.h"

namespace Doupo::Training
{
// All geometry is in UE cm. Mesh sections are surfaces, not one closed volume.
// Bits 0..5 correspond to Palm, Thumb, Index, Middle, Ring and Pinky.
struct FContactResult
{
    uint8 AtEnd = 0, During = 0;
    double Front = -DBL_MAX;
    bool PalmOrPair() const { return (AtEnd&1) || (AtEnd&(AtEnd-1)); }
};

class FContactGeometry
{
public:
    bool Load(const FString& Folder,bool Yield=false);
    FContactResult Query(bool Right,const FTransform& Hand,const FTransform& Forearm,
        const FTransform& FeetInPost,FVector Advance = FVector::ZeroVector) const;
    static constexpr int Bands[] = {66,79,82,92,95,105,106,107,108};
    static int ArcBand(double Distance,double& Alpha);
    FContactResult Strike(int Index,double Predicted,double FlightAge,
        const FTransform& FeetInPost,FVector Advance) const;
    bool IntersectsPost(FVector A,FVector B,FVector C) const;
#if WITH_EDITOR
    // Exact, non-swept triangle test for the editor-only LOD0 shoe probe.
    static bool OverlapTriangles(const FVector* A,const FVector* B);
#endif
    bool Probe(FVector Center, FVector Delta, bool& AtEnd) const;

private:
    struct FFace { FVector P[3]; FBox Box{ForceInit}; };
    struct FNode { FBox Box{ForceInit}; int Start=0, Count=0, A=-1, B=-1; };
    struct FSoft { uint16 Index; float Weight; FVector Point; };
    struct FPart
    {
        TArray<FVector> Vertices;
        TArray<FSoft> Weights;
        TArray<uint16> Indices;
    };
    // Component-axis deltas around bind pivots (ANIM-03 6698822).
    struct FBind { int Parent; FVector Offset; FQuat Reference; };
    FBind Bind[13];
    FTransform Track[3][11][13];
    TArray<FTransform> Lower[3];
    bool LoadArc(const FString& Folder);
    TArray<FFace> Post;
    TArray<FNode> Tree;
    FPart Sections[2][6];
    int Build(int Start,int Count);
    static bool Intersect(const FFace& End,const FFace& Fixed,FVector Delta,bool& AtEnd);
    bool Visit(int Node,const FFace& End,const FBox& Sweep,FVector Delta,bool& AtEnd) const;
};
}
