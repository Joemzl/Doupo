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
    bool Load(const FString& Folder);
    FContactResult Query(bool Right,const FTransform& Hand,const FTransform& Forearm,
        const FTransform& FeetInPost,FVector Advance = FVector::ZeroVector) const;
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
    TArray<FFace> Post;
    TArray<FNode> Tree;
    FPart Sections[2][6];
    int Build(int Start,int Count);
    static bool Intersect(const FFace& End,const FFace& Fixed,FVector Delta,bool& AtEnd);
    bool Visit(int Node,const FFace& End,const FBox& Sweep,FVector Delta,bool& AtEnd) const;
};
}
