#include "TrainingContact.h"
#include "Algo/Sort.h"
#include "Misc/Crc.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"

namespace Doupo::Training
{
bool FContactGeometry::Load(const FString& Folder,bool Yield)
{
    // The converter pins both source SHA256s. Check the compiled layouts before
    // accepting any count, index or weight. A mismatched pair is never queried.
    TArray<uint8> Mesh, Hands;
    if (!FFileHelper::LoadFileToArray(Mesh,*(Folder/TEXT("target.bin"))) ||
        !FFileHelper::LoadFileToArray(Hands,*(Folder/TEXT("hands.bin"))) ||
        Mesh.Num()!=172520 || Hands.Num()!=127534 ||
        FCrc::MemCrc32(Mesh.GetData(),Mesh.Num())!=0x6e774327 ||
        FCrc::MemCrc32(Hands.GetData(),Hands.Num())!=0x00946cbf) return false;
    auto ReadPoint=[](FArchive& Ar)
    {
        float X,Y,Z;
        Ar << X << Y << Z;
        return FVector(X,Y,Z);
    };
    FMemoryReader Surface(Mesh), Skin(Hands);
    Surface.Seek(8);
    Post.Reset();
    Tree.Reset();
    for (int I=0; I<4792; ++I)
    {
        FFace& Face = Post.AddDefaulted_GetRef();
        for (auto& V : Face.P) { V=ReadPoint(Surface); Face.Box+=V; }
    }
    Build(0,Post.Num());
    Skin.Seek(4);
    for (auto& Side : Sections)
    for (auto& Part : Side)
    {
        int V,F,W;
        Skin << V << F << W;
        if (V<=0 || V>2500 || F<=0 || F>4800 || W<0 || W>V) return false;
        Part.Vertices.SetNum(V);
        for (auto& Point : Part.Vertices) Point=ReadPoint(Skin);
        Part.Indices.SetNum(F*3);
        for (auto& I : Part.Indices) { Skin << I; if (I>=V) return false; }
        Part.Weights.SetNum(W);
        for (auto& Soft : Part.Weights)
        {
            Skin << Soft.Index << Soft.Weight;
            if (Soft.Index>=V || !(Soft.Weight>0 && Soft.Weight<=1)) return false;
            Soft.Point=ReadPoint(Skin);
        }
    }
    if (Skin.IsError() || !Skin.AtEnd() || !Surface.AtEnd() || !LoadArc(Folder)) return false;
    if (Yield)
    {
        TArray<uint8> Bytes;
        if (!FFileHelper::LoadFileToArray(Bytes,*(Folder/TEXT("yield.bin"))) || Bytes.Num()!=2184 ||
            FCrc::MemCrc32(Bytes.GetData(),Bytes.Num())!=0xf12758f1) return false;
        FMemoryReader Reader(Bytes);
        for (auto& Stroke : Track)
        for (auto& Joint : Stroke[2])
        {
            FQuat Q;
            FVector V;
            Reader << Q.X << Q.Y << Q.Z << Q.W << V.X << V.Y << V.Z;
            Joint=FTransform(Q.GetNormalized(),V);
        }
        if (Reader.IsError() || !Reader.AtEnd()) return false;
    }
    return true;
}

int FContactGeometry::Build(int Start,int Count)
{
    FNode Node;
    Node.Start=Start;
    Node.Count=Count;
    const int Index=Tree.AddDefaulted();
    auto Faces=MakeArrayView(Post).Slice(Start,Count);
    for (const auto& F : Faces) Node.Box+=F.Box;
    if (Count>8)
    {
        const FVector Span=Node.Box.GetSize();
        const int Axis=Span.X>Span.Y ? (Span.X>Span.Z ? 0 : 2) : (Span.Y>Span.Z ? 1 : 2);
        Algo::Sort(Faces,[Axis](const FFace& A,const FFace& B)
            { return A.Box.GetCenter()[Axis]<B.Box.GetCenter()[Axis]; });
        Node.A=Build(Start,Count/2);
        Node.B=Build(Start+Count/2,Count-Count/2);
    }
    Tree[Index]=Node;
    return Index;
}

bool FContactGeometry::Intersect(const FFace& End,const FFace& Fixed,FVector Delta,bool& AtEnd)
{
    // The strike pose is frozen at the exact action clock. Only translate by
    // the actual collision-limited advance. t=0 is contact frame, t=1 pre-step.
    double Enter=0, Exit=1;
    auto Overlap=[&](FVector Axis)
    {
        const double Sq=Axis.SizeSquared();
        if (Sq<1.e-22) return true;
        const double Eps=1.e-8*FMath::Sqrt(Sq);
        const double A0=Axis|End.P[0], A1=Axis|End.P[1], A2=Axis|End.P[2];
        const double B0=Axis|Fixed.P[0], B1=Axis|Fixed.P[1], B2=Axis|Fixed.P[2];
        double Lo=FMath::Min3(A0,A1,A2)-FMath::Max3(B0,B1,B2)-Eps;
        double Hi=FMath::Max3(A0,A1,A2)-FMath::Min3(B0,B1,B2)+Eps;
        const double Speed=Axis|Delta;
        if (FMath::Abs(Speed)<1.e-15) return Lo<=0 && Hi>=0;
        if (Speed<0) Swap(Lo,Hi);
        Enter=FMath::Max(Enter,Lo/Speed);
        Exit=FMath::Min(Exit,Hi/Speed);
        return Enter<=Exit;
    };
    FVector A[3], B[3];
    for (int I=0; I<3; ++I)
    {
        A[I]=End.P[(I+1)%3]-End.P[I];
        B[I]=Fixed.P[(I+1)%3]-Fixed.P[I];
    }
    const FVector N=A[0]^A[1], M=B[0]^B[1];
    if (N.SizeSquared()<1.e-22 || M.SizeSquared()<1.e-22 || !Overlap(N) || !Overlap(M)) return false;
    for (auto U : A)
        for (auto V : B)
            if (!Overlap(U^V)) return false;
    // Coplanar triangles also require in-plane separating axes.
    if ((N^M).SizeSquared()<1.e-16*N.SizeSquared()*M.SizeSquared())
    {
        for (auto U : A) if (!Overlap(N^U)) return false;
        for (auto V : B) if (!Overlap(M^V)) return false;
    }
    AtEnd |= Enter==0;
    return true;
}

bool FContactGeometry::Visit(int Node,const FFace& End,const FBox& Sweep,FVector Delta,bool& AtEnd) const
{
    const auto& N=Tree[Node];
    if (!Sweep.Intersect(N.Box)) return false;
    if (N.A>=0)
    {
        const bool First=Visit(N.A,End,Sweep,Delta,AtEnd);
        return AtEnd || Visit(N.B,End,Sweep,Delta,AtEnd) || First;
    }
    bool Any=false;
    for (int I=N.Start; I<N.Start+N.Count && !AtEnd; ++I)
        if (Sweep.Intersect(Post[I].Box)) Any |= Intersect(End,Post[I],Delta,AtEnd);
    return Any;
}

#if WITH_EDITOR
bool FContactGeometry::OverlapTriangles(const FVector* A,const FVector* B)
{
    bool End=false;
    return Intersect(FFace{{A[0],A[1],A[2]}},FFace{{B[0],B[1],B[2]}},FVector::ZeroVector,End);
}
#endif

bool FContactGeometry::IntersectsPost(FVector A,FVector B,FVector C) const
{
    FFace F{{A,B,C}};
    for (const auto& V : F.P) F.Box+=V;
    bool Touch=false;
    return Visit(0,F,F.Box,FVector::ZeroVector,Touch);
}

bool FContactGeometry::Probe(FVector Center,FVector Delta,bool& AtEnd) const
{
    AtEnd=false;
    FFace F;
    F.P[0]=Center+FVector(-.005,0,-.005);
    F.P[1]=Center+FVector(.005,0,-.005);
    F.P[2]=Center+FVector(0,0,.005);
    for (auto P : F.P) { F.Box+=P; F.Box+=P-Delta; }
    return Visit(0,F,F.Box,Delta,AtEnd);
}

FContactResult FContactGeometry::Query(bool Right,const FTransform& Hand,const FTransform& Forearm,
    const FTransform& FeetInPost,FVector Advance) const
{
    FContactResult Result;
    TArray<FVector> Points;
    for (int I=0; I<6; ++I)
    {
        const auto& Part=Sections[Right][I];
        Points.SetNumUninitialized(Part.Vertices.Num(),EAllowShrinking::No);
        for (int J=0; J<Points.Num(); ++J) Points[J]=Hand.TransformPosition(Part.Vertices[J]);
        for (const auto& W : Part.Weights)
            Points[W.Index]+=W.Weight*(Forearm.TransformPosition(W.Point)-Hand.TransformPosition(Part.Vertices[W.Index]));
        FBox Bounds(ForceInit);
        for (auto& V : Points)
        {
            Result.Front=FMath::Max(Result.Front,V.X);
            V=FeetInPost.TransformPosition(V);
            Bounds+=V;
        }
        if (!(Bounds+Bounds.ShiftBy(-Advance)).Intersect(Tree[0].Box)) continue;
        bool AtEnd=false;
        for (int J=0; J<Part.Indices.Num() && !AtEnd; J+=3)
        {
            FFace F;
            for (int K=0; K<3; ++K)
            {
                F.P[K]=Points[Part.Indices[J+K]];
                F.Box+=F.P[K];
            }
            if (Visit(0,F,F.Box+F.Box.ShiftBy(-Advance),Advance,AtEnd)) Result.During |= 1<<I;
        }
        if (AtEnd) Result.AtEnd |= 1<<I;
    }
    return Result;
}

bool FContactGeometry::LoadArc(const FString& Folder)
{
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes,*(Folder/TEXT("arc.bin"))) || Bytes.Num()!=39592 ||
        FCrc::MemCrc32(Bytes.GetData(),Bytes.Num())!=0x0398efe7) return false;
    FMemoryReader Reader(Bytes);
    Reader.Seek(4);
    auto Rotation=[&]()
    {
        FQuat Q;
        Reader << Q.X << Q.Y << Q.Z << Q.W;
        return Q.GetNormalized();
    };
    auto Translation=[&]()
    {
        FVector P;
        Reader << P.X << P.Y << P.Z;
        return P;
    };
    auto Pose=[&]()
    {
        const FQuat Q=Rotation();
        return FTransform(Q,Translation());
    };
    for (auto& B : Bind)
    {
        Reader << B.Parent;
        B.Offset=Translation();
        B.Reference=Rotation();
    }
    for (auto& Hit : Track)
        for (auto& Row : Hit)
            for (auto& Joint : Row) Joint=Pose();
    constexpr int Count[] = {34,13,217};
    for (int I=0; I<3; ++I)
    {
        Lower[I].SetNum(Count[I]);
        for (auto& Key : Lower[I]) Key=Pose();
    }
    return !Reader.IsError() && Reader.AtEnd();
}

int FContactGeometry::ArcBand(double Distance,double& Alpha)
{
    const double D=FMath::Clamp(Distance,66.,108.);
    int J=0;
    while (J<7 && D>Bands[J+1]) ++J;
    Alpha=(D-Bands[J])/(Bands[J+1]-Bands[J]);
    return J;
}

FContactResult FContactGeometry::Strike(int Index,double Predicted,double FlightAge,
    const FTransform& FeetInPost,FVector Advance) const
{
    const auto& Hit=Track[Index-1];
    auto Blend=[](const FTransform& A,const FTransform& B,double W)
    {
        return FTransform(FQuat::Slerp(A.GetRotation(),B.GetRotation(),W),
            FMath::Lerp(A.GetTranslation(),B.GetTranslation(),W));
    };
    auto Sample=[&](int Clip,double T)
    {
        const auto& Keys=Lower[Clip];
        const double X=FMath::Clamp(T*60.,0.,double(Keys.Num()-1));
        const int J=FMath::Min(int(X),Keys.Num()-2);
        return Blend(Keys[J],Keys[J+1],X-J);
    };
    double W;
    const int A=2+ArcBand(Predicted,W);
    const int Hand=Index==2 ? 12 : 8;
    FTransform World[13];
    for (int J=0; J<=Hand; ++J)
    {
        FTransform Local;
        if (J>0) Local=FlightAge>=0 ? Hit[1][J] : Blend(Hit[A][J],Hit[A+1][J],W);
        else if (FlightAge<0) Local=Hit[0][0];
        else if (FlightAge<.55) Local=Sample(0,FlightAge);
        else
        {
            const double T=FlightAge-.55;
            Local=Blend(Sample(1,T),Sample(2,T),FMath::SmoothStep(.10,.20,T));
        }
        Local.AddToTranslation(Bind[J].Offset);
        World[J]=J==0 ? Local : Local*World[Bind[J].Parent];
    }
    for (int J=Hand-1; J<=Hand; ++J)
        World[J].SetRotation(World[J].GetRotation()*Bind[J].Reference);
    return Query(Index==2,World[Hand],World[Hand-1],FeetInPost,Advance);
}
}
