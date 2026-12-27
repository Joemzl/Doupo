#include "Training/TrainingPawn.h"
#include "TrainingContact.h"
#include "TrainingCourt.h"
#if WITH_EDITOR
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#endif
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "SceneView.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "UObject/UObjectIterator.h"
#include "Misc/Guid.h"
#include "Misc/EngineVersion.h"
#include "Misc/SecureHash.h"
#include "Modules/ModuleManager.h"

using namespace Doupo::Training;

// Measure the view after PlayerCameraManager has applied its final POV.
// CalcCamera's input angle is not necessarily the horizontal projection angle.
void ATrainingPawn::LogProjection() const
{
    if (!Trace || Frame<=0) return;
    auto* PC = Cast<APlayerController>(Controller);
    ULocalPlayer* Local = PC ? PC->GetLocalPlayer() : nullptr;
    auto* Client = GetWorld()->GetGameViewport();
    FSceneViewProjectionData Data;
    if (!Client || !Client->Viewport || !Local || !PC->PlayerCameraManager ||
        !Local->GetProjectionData(Client->Viewport,Data)) return;
    const FIntRect& Rect = Data.GetConstrainedViewRect();
    const FMatrix VP = Data.ComputeViewProjectionMatrix();
    auto Pixel = [&](const FVector& Point)
    {
        FVector2D Screen;
        if (!FSceneView::ProjectWorldToScreen(Point,Rect,VP,Screen)) return FVector2D(-1,-1);
        return Screen;
    };
    const FVector Top = Dummy->GetComponentTransform().TransformPosition(FVector(0,0,160));
    const FVector2D Target = Pixel(Top), Hand = Pixel(Palm());
    FVector2D Check;
    const bool Projected = PC->ProjectWorldLocationToScreen(Top,Check);
    const auto& POV = PC->PlayerCameraManager->GetCameraCacheView();
    const auto Axis = POV.AspectRatioAxisConstraint.Get(Local->AspectRatioAxisConstraint.GetValue());
    UE_LOG(LogTemp,Display,TEXT("M1Projection frame=%d width=%d height=%d axis=%d input=%.3f aspect=%.6f horizontal=%.4f vertical=%.4f yaw=%.4f post=(%.2f,%.2f) palm=(%.2f,%.2f) delta=%.4f near=%.3f"),
        Frame-1,Rect.Width(),Rect.Height(),int(Axis),POV.FOV,POV.AspectRatio,
        2.*FMath::RadiansToDegrees(FMath::Atan(1./Data.ProjectionMatrix.M[0][0])),
        2.*FMath::RadiansToDegrees(FMath::Atan(1./Data.ProjectionMatrix.M[1][1])),
        POV.Rotation.Yaw,Target.X,Target.Y,Hand.X,Hand.Y,Projected ? FVector2D::Distance(Check,Target) : -1.,POV.PerspectiveNearClipPlane);
}

void ATrainingPawn::LogRun()
{
    const TCHAR* Args = FCommandLine::Get();
    FString Build = TEXT("unversioned"), Run, Branch = TEXT("local");
    int32 FPS = 0;
    FParse::Value(Args,TEXT("M1Build="),Build);
    FParse::Value(Args,TEXT("M1RunId="),Run);
    FParse::Value(Args,TEXT("M1Branch="),Branch);
    FParse::Value(Args,TEXT("fps="),FPS);
    if (Run.IsEmpty() || !Replay) Run = FGuid::NewGuid().ToString(EGuidFormats::Digits);
    // A bare editor Play has no Git command line. Join its run to the
    // separately measured module on disk, without claiming a branch or SHA.
    RunIdentity=Run;
    const bool PIE=GetWorld()->WorldType==EWorldType::PIE;
    const bool Automated=GIsAutomationTesting || FCString::Strifind(Args,TEXT("Automation RunTests"))!=nullptr;
    const bool Game=FParse::Param(Args,TEXT("game")) || !GIsEditor;
    const bool RT=Replay && FParse::Param(Args,TEXT("M1Realtime"));
    const TCHAR* SessionRole=Automated ? (PIE ? TEXT("AutoPIE") : TEXT("Automation")) :
        Replay ? (RT ? TEXT("Realtime") : TEXT("Replay")) : PIE ? TEXT("PIE") : Game ? TEXT("Game") : TEXT("Other");
    bool Overrides=false;
    for (auto* Param : {TEXT("-M1CL05"),TEXT("-M1Fixture"),TEXT("-M1Fit"),TEXT("-M1Shoulder="),TEXT("-M1Close"),TEXT("-M1Stop="),
         TEXT("-M1Arm="),TEXT("-M1Reach="),TEXT("-M1LockArm="),TEXT("-M1Height="),TEXT("-M1Pitch="),TEXT("-M1Far="),
         TEXT("-M1Orbit="),TEXT("-M1Unlocked"),TEXT("-M1Side"),TEXT("-M1No"),TEXT("-M1Legacy"),TEXT("-M1Clean"),
         TEXT("-M1NearTrial"),TEXT("-M1Study"),TEXT("-M1DodgeView"),TEXT("-M1Motion"),TEXT("-M1Audit"),TEXT("-M1Art27")})
        Overrides |= FCString::Strifind(Args,Param)!=nullptr;
    FString Receipt=TEXT("manual");
    FParse::Value(Args,TEXT("M1Receipt="),Receipt);
    UE_LOG(LogTemp,Display,TEXT("M1Origin run=%s receipt=%s utc=%s role=%s pie=%d game=%d auto=%d assisted=%d replay=%d offscreen=%d map=%s"),
        *Run,*Receipt,*FDateTime::UtcNow().ToIso8601(),SessionRole,PIE,Game,Automated,Overrides,Replay,FParse::Param(Args,TEXT("RenderOffscreen")),*GetWorld()->GetPackage()->GetName());
    {
#if WITH_EDITOR
        const FString Binary=FModuleManager::Get().GetModuleFilename(TEXT("Doupo"));
#else
        const FString Binary=FPlatformProcess::ExecutablePath();
#endif
        const FMD5Hash Digest=FMD5Hash::HashFile(*Binary);
        UE_LOG(LogTemp,Display,TEXT("M1Binary run=%s md5=%s bytes=%lld module=%s"),*Run,
            *LexToString(Digest),IFileManager::Get().FileSize(*Binary),*FPaths::GetCleanFilename(Binary));
    }
    UE_LOG(LogTemp,Display,TEXT("M1Run build=%s run=%s fps=%d branch=%s dirty=%d engine=%s nullrhi=%d fixed=%d source=FPlatformTime"),
        *Build,*Run,FPS,*Branch,FParse::Param(Args,TEXT("M1Dirty")),*FEngineVersion::Current().ToString(),
        GUsingNullRHI,FApp::UseFixedTimeStep());
}

void ATrainingPawn::LogSample(const FInput& Input)
{
    FMinimalViewInfo View;
    CalcCamera(0,View);
    const FVector Eye = View.Location;
    const FRotator R = View.Rotation;
    const bool Bones = Body->GetSkeletalMeshAsset() && Body->GetBoneIndex(TEXT("foot_l"))!=INDEX_NONE &&
        Body->GetBoneIndex(TEXT("foot_r"))!=INDEX_NONE && Body->GetBoneIndex(TEXT("pelvis"))!=INDEX_NONE;
    if (Bones)
    {
        const auto& Cam=Loop.Camera;
        const FVector Hip=Body->GetBoneLocation(TEXT("pelvis"));
        UE_LOG(LogTemp,Display,TEXT("M1Sight frame=%d axis=%.3f optical=%.3f bearing=%.3f hipRay=%.5f rise=%.3f"),
            Frame,Cam.Yaw,Cam.Angles.Yaw,(Loop.T-Loop.P).Rotation().Yaw,
            Doupo::Training::SweepRocks(Hip,Cam.Eye-Hip,0,nullptr,true),Cam.Rise);
    }
    UE_LOG(LogTemp,Display,TEXT("M1Sample frame=%d round=%d t=%.6f real=%.6f action=%s stage=%d id=%d lock=%d p=(%.4f,%.4f,%.4f) capsuleZ=%.4f vz=%.4f air=%d target=(%.4f,%.4f) face=(%.5f,%.5f) axis=(%.5f,%.5f) eye=(%.3f,%.3f,%.3f) yaw=%.3f pitch=%.3f arm=%.3f lag=%.3f bones=%d input=(%.2f,%.2f,%d,%d,%d,%d,%d,%d) mode=%s qi=%.6f pullCD=%.6f burstCD=%.6f dodgeCD=%.6f hits=%d damage=%d chain=%d buffer=%s lesson=%d run=%s"),
        Frame,Loop.Round,Loop.Clock,Loop.Real,Doupo::Training::Name(Loop.Move),int(Loop.Stage),Loop.Id,Loop.Camera.Locked,
        Loop.P.X,Loop.P.Y,Loop.Height,GetActorLocation().Z,Loop.VerticalSpeed,Loop.Airborne,Loop.T.X,Loop.T.Y,
        Loop.Facing.X,Loop.Facing.Y,Loop.DodgeAxis.X,Loop.DodgeAxis.Y,Eye.X,Eye.Y,Eye.Z,R.Yaw,R.Pitch,
        Loop.Camera.Arm,(Loop.Camera.Follow-Loop.P).Size2D(),Bones,Input.Forward,Input.Right,
        Input.Jump,Input.Dodge,int(Input.Attack),Input.Lock,Input.Mode,Input.Reset,
        Loop.Guide.Step==ELesson::Free ? TEXT("Free") : TEXT("Tutorial"),Loop.Qi,Loop.PullCD,Loop.BurstCD,Loop.DodgeCD,
        Loop.Hits,Loop.Damage,Loop.Chains,Doupo::Training::Name(Loop.Buffer),int(Loop.Guide.Step),*RunIdentity);
    if (Motion && Frame%FMath::Max(1,FMath::RoundToInt(.5/FApp::GetDeltaTime()))==0)
        UE_LOG(LogTemp,Display,TEXT("M1Lens frame=%d fov=%.2f near=%.2f shoulder=%.1f side=%d"),
            Frame,View.FOV,View.PerspectiveNearClipPlane,Loop.Shoulder,Side);
    if (Bones)
    {
        auto At = [this](FName Bone)
        {
            return Body->GetBoneIndex(Bone)==INDEX_NONE ? FString(TEXT("NA")) : Body->GetSocketLocation(Bone).ToString();
        };
        if (Loop.PunchIndex())
        {
            const auto& Fit = Loop.PunchFit;
            const int A = Fit.Eligible() ? Fit.Distances[Fit.Low] : -1;
            const int B = Fit.Eligible() ? Fit.Distances[Fit.Low+1] : -1;
            UE_LOG(LogTemp,Display,TEXT("M1Fit frame=%d round=%d id=%d step=%d lock=%d air=%d predicted=%.4f actual=%.4f residual=%.4f short=%d a=%d b=%d w=%.6f bias=%.3f"),
                Frame,Loop.Round,Loop.Id,Loop.PunchIndex(),Loop.Camera.Locked,Loop.AirAttack,Fit.Distance,Loop.Distance(),
                FVector::Dist2D(Fit.End,Loop.P),UseCloseStudy && Fit.Eligible(),A,B,Fit.Weight,Loop.FitBias);
        }
#if WITH_EDITOR
        // Diagnostic only. The boots have no facial/finger morphs. Test the
        // actual skinned LOD0 boot triangles against the unchanged post, never
        // a projected overlap, and never feed these measurements into Resolve.
        if (Study && Loop.FistGeometry && Replay && FParse::Param(FCommandLine::Get(),TEXT("M1Soles")) &&
            (StepReview || BodyReview || FParse::Param(FCommandLine::Get(),TEXT("M1JumpFollow")) ||
                Loop.Round==8 || Loop.Round==9 || (Loop.Round>=16 && Loop.Round!=27)))
        {
            auto* Mesh=Body->GetSkeletalMeshRenderData();
            auto* Weights=Body->GetSkinWeightBuffer(0);
            if (Mesh && !Mesh->LODRenderData.IsEmpty() && Weights)
            {
                const auto& LOD=Mesh->LODRenderData[0];
                TArray<FMatrix44f> Matrix;
                Body->GetCurrentRefToLocalMatrices(Matrix,0);
                TArray<FVector3f> Positions;
                USkinnedMeshComponent::ComputeSkinnedPositions(Body,Positions,Matrix,LOD,*Weights);
                TArray<uint32> Indices;
                LOD.MultiSizeIndexContainer.GetIndexBuffer(Indices);
                const auto& Basis=LOD.StaticVertexBuffers.PositionVertexBuffer;
                const auto Component=Body->GetComponentTransform();
                double MinZ[2]={DBL_MAX,DBL_MAX},Radius=DBL_MAX,NearestZ=0;
                int Count=0,Overlap=0;
                // A proxy-shoe overlap is not evidence of a skinned boot collision.
                // Both orbit joins and both lateral starts. Only in the
                // explicit offline sole trace, never during normal gameplay.
                const bool PairProbe=FParse::Param(FCommandLine::Get(),TEXT("M1JumpFollow")) &&
                    (((Loop.Round==2 || Loop.Round==4) && Loop.Real>=1.10 && Loop.Real<=1.45) ||
                    ((Loop.Round==5 || Loop.Round==6) && Loop.Real<=.40));
                struct FBootFace { FVector P[3]; FBox Bounds; };
                TArray<FBootFace> Boots[2];
                FBox FootBounds[2]={FBox(ForceInit),FBox(ForceInit)};
                for (int J=0; J+2<Indices.Num(); J+=3)
                {
                    FVector V[3];
                    int K=0;
                    for (; K<3; ++K)
                    {
                        const uint32 I=Indices[J+K];
                        if (Basis.VertexPosition(I).Z>22.f) break;
                        V[K]=Component.TransformPosition(FVector(Positions[I]))-Loop.T;
                    }
                    if (K<3) continue;
                    ++Count;
                    if (PairProbe)
                    {
                        const int BootSide=Basis.VertexPosition(Indices[J]).Y>0 ? 1 : 0;
                        const FBox Bounds(V,3);
                        Boots[BootSide].Add(FBootFace{{V[0],V[1],V[2]},Bounds});
                        FootBounds[BootSide]+=Bounds;
                    }
                    for (int N=0; N<3; ++N)
                    {
                        const int FootSide=Basis.VertexPosition(Indices[J+N]).Y>0 ? 1 : 0;
                        MinZ[FootSide]=FMath::Min(MinZ[FootSide],V[N].Z);
                        if (V[N].Size2D()<Radius) { Radius=V[N].Size2D(); NearestZ=V[N].Z; }
                    }
                    Overlap+=Loop.FistGeometry->IntersectsPost(V[0],V[1],V[2]);
                }
                if (PairProbe)
                {
                    int Pairs=0,Hits=0;
                    for (const auto& A : Boots[0])
                    {
                        if (!A.Bounds.Intersect(FootBounds[1])) continue;
                        for (const auto& B : Boots[1])
                        {
                            if (!B.Bounds.Intersect(A.Bounds)) continue;
                            ++Pairs;
                            Hits+=Doupo::Training::FContactGeometry::OverlapTriangles(A.P,B.P);
                        }
                    }
                    UE_LOG(LogTemp,Display,TEXT("M1Boot frame=%d round=%d triangles=%d,%d pairs=%d intersections=%d"),
                        Frame,Loop.Round,Boots[0].Num(),Boots[1].Num(),Pairs,Hits);
                }
                UE_LOG(LogTemp,Display,TEXT("M1Sole frame=%d round=%d triangles=%d touch=%d radius=%.4f z=%.4f left=%.4f right=%.4f"),
                    Frame,Loop.Round,Count,Overlap,Radius,NearestZ,MinZ[0],MinZ[1]);
            }
        }
#endif
        UE_LOG(LogTemp,Display,TEXT("M1Bones frame=%d round=%d left=(%s) right=(%s) ballL=(%s) ballR=(%s) hip=(%s) chest=(%s) handL=(%s) handR=(%s)"),
            Frame,Loop.Round,*At(TEXT("foot_l")),*At(TEXT("foot_r")),*At(TEXT("ball_l")),*At(TEXT("ball_r")),
            *At(TEXT("pelvis")),*At(TEXT("spine_02")),*At(TEXT("hand_l")),*At(TEXT("hand_r")));
    }
}

// A separate fixture: each two-second segment is reset and placed explicitly.
// Only the start transform is seeded. Subsequent frames use normal inputs.
namespace
{
// Relative to each ordinary input edge. The final four cuts repeat
// on an independent fresh round, including the arrival hit stop.
constexpr double ResetProofCuts[]={7.133333333,11.,12.766666667,14.7,16.8,19.};
}

FInput ATrainingPawn::MotionInput(double Dt)
{
    static constexpr const TCHAR* Cases[] = {
        TEXT("C6-Free"),TEXT("C6-LockMove"),TEXT("B9-PullBurst"),TEXT("B9-Burst"),
        TEXT("B9-High"),TEXT("B9-LandFist"),TEXT("C5-FreeBack"),TEXT("C5-LockBack"),
        TEXT("C5-Left"),TEXT("C5-Right"),TEXT("C5-Neutral"),TEXT("C5-Blocked"),
        TEXT("A4-AirReset"),TEXT("B9-Rim"),TEXT("B9-Post"),TEXT("B9-Deny"),
        TEXT("C3-127"),TEXT("C3-140"),TEXT("C3-168"),TEXT("C3-169"),
        TEXT("C4-550"),TEXT("C4-220"),TEXT("C4-170"),TEXT("C5-Forward"),
        TEXT("B3-Pass"),TEXT("B3-Clip"),TEXT("B3-Near"),TEXT("A4-ResetPull"),TEXT("C5-Double"),TEXT("C5-RimRetry"),
        TEXT("A4-Qi"),TEXT("A4-Arrive"),TEXT("A4-Wave"),TEXT("A4-Step"),
        TEXT("B6-BackBurst"),TEXT("B2-RefuseCast"),TEXT("C4-Orbit"),TEXT("C5-InstantPull"),TEXT("B2-BurstCancel")
    };
    const int32 Hz = FMath::RoundToInt(1./Dt);
    const bool FistProof=!Study && FParse::Param(FCommandLine::Get(),TEXT("M1FistProof"));
    const int32 Span = 2*Hz, Slot = Frame/Span+(FistProof ? 16 : 0), Tick = Frame%Span;
    FInput In;
    if (Shots && TrialBody && FParse::Param(FCommandLine::Get(),TEXT("M1Portrait")))
    {
        MotionFrames=10*Hz;
        if (Frame>=Hz && Frame<5*Hz) In.Yaw=90.*Dt;
        if (Frame>=6*Hz && Frame<6*Hz+FMath::RoundToInt(.55*Hz)) In.Forward=1.;
        if (Frame>=7*Hz && Frame<9*Hz) In.Yaw=-90.*Dt;
        return In;
    }
    if (Study)
    {
        static constexpr int Distances[] = {550,220,170,108,66,66,550,66,66,108,108,108,550,550,140};
        const bool ContactShots=FParse::Param(FCommandLine::Get(),TEXT("M1ContactShots"));
        const bool JumpFollow=FParse::Param(FCommandLine::Get(),TEXT("M1JumpFollow"));
        const bool Cover=FParse::Param(FCommandLine::Get(),TEXT("M1CoverShots"));
        const bool PalmProof=BodyReview && FParse::Param(FCommandLine::Get(),TEXT("M1PalmProof"));
        const bool Controls=Cover && FParse::Param(FCommandLine::Get(),TEXT("M1ControlProof"));
        if (FParse::Param(FCommandLine::Get(),TEXT("M1ResetProof")))
        {
            MotionFrames=20*Hz;
            const auto At=[=,this](double T){ return Frame==FMath::RoundToInt(Hz*T); };
            if (At(0) || At(5.5) || At(14.5) || At(16.5) || At(18.5)) In.Attack=EMove::Pull;
            if (At(18.7)) In.Attack=EMove::Burst;
            if (Frame>=Hz && Frame<3*Hz/2) In.Forward=-1.;
            In.Reset=At(6.5) || At(12.) || At(14.) || At(16.) || At(18.);
            In.Dodge=At(7.);
            In.Jump=At(12.5);
            // Walk around the relocated post. At 30 Hz use two opposing
            // diagonals to cover the final 30 cm exactly.
            if (Frame>=8*Hz && Frame<8*Hz+3*Hz/10) In.Right=1.;
            const int Walk=Frame-9*Hz;
            if (Walk>=0 && Walk<55*Hz/60) In.Forward=1.;
            if (Hz==30 && (Walk==26 || Walk==27))
            {
                In.Forward=.75;
                In.Right=(Walk==26 ? 1. : -1.)*FMath::Sqrt(.4375);
            }
            if (Frame>=10*Hz && Frame<10*Hz+3*Hz/10) In.Right=-1.;
            for (const double Cut : ResetProofCuts)
            {
                if (At(Cut)) In.Reset=true;
                if (Frame==FMath::RoundToInt(Hz*Cut)+1) In.Attack=EMove::Pull;
            }
            return In;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("M1OmitProof")))
        {
            MotionFrames=16*Hz;
            const auto At=[=,this](double T) { return Frame==FMath::RoundToInt(Hz*T); };
            In.Lock=At(0);
            if (Frame<Hz) In.Forward=1.;
            if (At(1.1) || At(1.74) || At(2.42)) In.Attack=EMove::Punch1;
            if (Frame>=FMath::RoundToInt(3.6*Hz) && Frame<FMath::RoundToInt(4.34*Hz)) In.Forward=-1.;
            if (At(4.7) || At(13.)) In.Attack=EMove::Pull;
            if (At(5.2) || At(13.55)) In.Attack=EMove::Burst;
            // Try the last closed edge and the first open edge. Only a
            // discarded simulation advances ahead of the displayed state.
            if (Loop.Chains==1 && Loop.Move==EMove::Burst && !Loop.Guide.Dodged)
            {
                FLoop Probe=Loop;
                Probe.Advance({},Dt);
                if (Loop.CanDodge() || Probe.CanDodge())
                {
                    In.Dodge=true;
                    In.Forward=-1.;
                    UE_LOG(LogTemp,Display,TEXT("M1OmitEdge frame=%d displayed=%d canDodge=%d hits=%d damage=%d"),
                        Frame,Frame-1,Loop.CanDodge(),Loop.Hits,Loop.Damage);
                }
            }
            return In;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("M1ResourceProof")))
        {
            // Spend the initial 50 through real inputs. Rejection and
            // recovery must occur in the same round, with natural regen.
            MotionFrames=46*Hz;
            if (Frame>=22*Hz)
            {
                const int R=(Frame-22*Hz)%(12*Hz)-1;
                In.Reset=R<0;
                In.Mode=R==0; // F5 retains mode, H switches once per run.
                if (R==0 || R==7*Hz-1 || R==7*Hz+Hz/2) In.Attack=EMove::Burst;
                if (R==10*Hz-1) In.Attack=EMove::Pull;
                return In;
            }
            if (Frame>=10*Hz)
            {
                // F5 consumes its own tick. Burst twice into empty space.
                // Natural recovery reaches 20 exactly at ten combat seconds.
                const int R=Frame-10*Hz-1;
                In.Reset=R<0;
                if (R==0 || R==1 || R==Hz || R==7*Hz-1 || R==7*Hz) In.Attack=EMove::Burst;
                if (R==8*Hz || R==10*Hz-1 || R==10*Hz) In.Attack=EMove::Pull;
                return In;
            }
            const auto At=[=,this](double T) { return Frame==FMath::RoundToInt(Hz*T); };
            In.Mode=At(0.);
            if (At(.1) || At(.95) || At(5.6) || At(7.4)) In.Attack=EMove::Pull;
            if (At(1.3)) In.Attack=EMove::Burst;
            if (Frame>=3*Hz && Frame<3.3*Hz) In.Forward=-1.;
            return In;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("M1RetryProof")))
        {
            MotionFrames=26*Hz;
            const auto At=[=,this](double T) { return Frame==FMath::RoundToInt(Hz*T); };
            const double T=Frame*Dt;
            In.Lock=At(0) || At(21.4);
            In.Reset=At(18.5) || At(22.6);
            In.Mode=At(18.6) || At(24.5);
            if (T<1.) In.Forward=1.;
            if (At(1.1) || At(1.74) || At(2.42)) In.Attack=EMove::Punch1;
            if (At(3.55)) { In.Forward=-1; In.Dodge=true; }
            if (At(4.) || At(10.1) || At(16.5)) In.Attack=EMove::Pull;
            if (T>=11.2 && T<11.4) In.Forward=-1;
            if (At(17.05)) In.Attack=EMove::Burst;
            if (At(19.)) { In.Pitch=-50; In.Yaw=-5; }
            if (At(19.7)) In.Yaw=5;
            if (At(20.3)) In.Yaw=95;
            if (At(20.9)) In.Yaw=85;
            if (At(23.)) In.Pitch=40;
            return In;
        }
        // Six seconds per case. Keep the original 60 Hz steering sequence
        // through frame 4784 (case-local frame 104), then release all keys.
        if (Controls && FParse::Param(FCommandLine::Get(),TEXT("M1HoldProof")))
        {
            const int Case=Frame/(3*Span), K=Frame%(3*Span);
            const double T=K*Dt;
            MotionFrames=(Veil ? 12 : 5)*3*Span;
            if (Frame>=MotionFrames) return In;
            if (K==0)
            {
                if (Frame)
                {
                    Loop.Reset();
                    Seeding=true;
                    Present(Loop.Events[0]);
                    Seeding=false;
                }
                if (Case<2 || Case>=4) Loop.P.Y=Loop.T.Y+108.;
                else if (Case==2)
                {
                    Loop.P.Y=Loop.T.Y+120.;
                    Loop.Camera.Yaw=-101.5;
                    Loop.Facing=FRotator(0,Loop.Camera.Yaw,0).Vector();
                }
                else
                {
                    Loop.P={-90,-115,0};
                    Loop.T={75,105,0};
                    Loop.Facing=(Loop.T-Loop.P).GetSafeNormal();
                    Loop.Camera.Yaw=Loop.Facing.Rotation().Yaw;
                }
                Loop.Camera.Follow=Loop.P;
                Loop.Camera.Update(Loop.P,Loop.T,0,0,0,Loop.Shoulder);
                UE_LOG(LogTemp,Display,TEXT("M1Hold case=%d first=%d last=%d"),Case,Frame,Frame+3*Span-1);
            }
            if (Case<2 || Case>=4)
            {
                In.Lock=K==0 || K==FMath::RoundToInt(.53*Hz) || (Case==1 && K==3*Hz);
                In.Dodge=K==FMath::RoundToInt(.4*Hz);
                if (In.Dodge) In.Right=-1;
                if (T>=.53 && T<(Case==5 ? 2. : 1.75))
                {
                    In.Forward=1;
                    if (T>=.9) In.Right=1;
                    if (T>=1.25) In.Yaw=75.*Dt;
                }
                if (Case==4 && K==FMath::CeilToInt(1.75*Hz)) In.Yaw=4.438;
                if (Case==4 && T>=4. && T<4.5) In.Yaw=-30.*Dt;
                if (Case==6 && T>=3. && T<3.35) In.Forward=1.;
                if (Case==7 && K==3*Hz) In.Attack=EMove::Pull;
                if (Case==8 && K==3*Hz) { In.Dodge=true; In.Forward=-1; }
                if (Case==9 && K==3*Hz) In.Reset=true;
                if (Case==10 && K==3*Hz) { In.Lock=true; In.Attack=EMove::Burst; }
                if (Case==11 && K==3*Hz) { In.Yaw=174.; In.Attack=EMove::Burst; }
                if (Case==0 && T>=3. && T<4.) In.Yaw=70.*Dt;
            }
            else if (Case==2) In.Lock=K==4*Hz;
            else
            {
                In.Lock=K==0;
                In.Dodge=K==FMath::RoundToInt(.4*Hz);
                if (In.Dodge) In.Forward=-1;
                if (T>=1.1 && T<1.6) In.Forward=1;
            }
            return In;
        }
        const int Slots=Controls ? 40 : PalmProof ? 25 : Cover ? 37 : JumpFollow ? 6 : ContactShots ? 35 : BodyReview ? 16 : StepReview ? (Circles[0] ? 6 : 4) : UE_ARRAY_COUNT(Distances)+(Loop.MotionC3 ? 12 : 0);
        MotionFrames=Slots*Span;
        if (Slot>=Slots) return In;
        if (Tick==0)
        {
            if (Frame)
            {
                Loop.Reset();
                Seeding = true;
                Present(Loop.Events[0]);
                Seeding = false;
            }
            if (Slot>=1 && Slot<=2) Loop.T.Y = 130;
            Loop.P.Y = Loop.T.Y+(Slot<15 ? Distances[Slot] : 550);
            if (Slot>=24) Loop.P.Y=Loop.T.Y+66;
            if (Slot==15) Loop.P.Y=560;
            if (Slot==17 || Slot==19 || Slot==20) Loop.P.Y=-92;
            if (Cover)
            {
                Loop.Camera.Framing.ProbeHips=Controls || Slot>=27;
                Loop.Camera.Framing.DodgeView=Controls || Slot>=29;
                if (Slot>=29) Loop.P.Y=Loop.T.Y+108.;
                if (Slot==33 || Slot==34) { Loop.T.Y=-240; Loop.P.Y=85; }
            }
            if (Slot==18 || (Cover && (Slot==27 || Slot==28))) { Loop.P={-90,-115,0}; Loop.T={75,105,0}; Loop.Facing=(Loop.T-Loop.P).GetSafeNormal(); Loop.Camera.Yaw=Loop.Facing.Rotation().Yaw; }
            if (Slot==21 || Slot==22) Loop.P.Y=-73;
            if (Slot==13 && !BodyReview) { Loop.P = {-50,-270,0}; Loop.T = {-50,180,0}; Loop.Camera.Yaw = 90; Loop.Facing = FVector(0,1,0); }
            if (JumpFollow)
            {
                Loop.P=FVector(0,510,0);
                Loop.T=FVector(0,-225,0);
                if (Slot>=4) Loop.P=FVector(Slot==4 ? -455 : 455,55,0);
            }
            if (ContactShots && Slot>=27)
            {
                Loop.P.Y=Loop.T.Y+134;
                if (Slot==34) Loop.P.Y=Loop.T.Y+140;
                if (Slot==28 || Slot==29 || Slot==31) Loop.P.Y=Loop.T.Y+550;
                if (Slot==30) { Loop.T={75,-530,0}; Loop.P={75,20,0}; }
                if (Slot==32) Loop.P.Y=Loop.T.Y+220;
            }
            if (BodyReview)
            {
                Loop.T={0,-100,0};
                Loop.P={0,450,0};
                if (Slot>=4 && Slot<13) { Loop.T.Y=-240; Loop.P.Y=85; }
                if (Slot==4) { Loop.T={115,-430,0}; Loop.P={115,120,0}; }
                if (Slot==13 || Slot==15) Loop.P.Y=40;
                if (PalmProof && Slot>=16)
                {
                    Loop.Camera.Yaw=Slot==18 ? 90 : -90;
                    Loop.Facing=FRotator(0,Loop.Camera.Yaw,0).Vector();
                    Loop.P.Y=Loop.T.Y+(Slot==16 ? 66 : Slot==17 ? 395 : Slot==19 ? 550 : 220);
                }
            }
            if (StepReview)
            {
                Loop.T=Slot==3 ? FVector(-50,130,0) : FVector::ZeroVector;
                Loop.P=Loop.T+FVector(0,Slot==2 ? 220 : Slot>=4 ? 108 : 66,0);
            }
            Loop.Camera.Follow = Loop.P;
            Loop.Camera.Update(Loop.P,Loop.T,0,0,0,Loop.Shoulder);
            UE_LOG(LogTemp,Display,TEXT("M1Study slot=%d first=%d last=%d round=%d d=%.2f"),Slot,Frame,Frame+Span-1,Loop.Round,Loop.Distance());
        }
        auto AtTime = [=](double Time) { return Tick==FMath::RoundToInt(Hz*Time); };
        if (JumpFollow)
        {
            const double T=Tick*Dt;
            if (Slot>=4)
            {
                if (T>=.10 && T<1.60) In.Right=Slot==4 ? 1 : -1;
                return In;
            }
            In.Lock=Slot%2==1 && Tick==0;
            In.Jump=AtTime(.30);
            In.Forward=T>=.10 && T<1.25;
            if (T>=.95 && T<1.50)
            {
                In.Right=Slot<2 ? 1. : -1.;
                if (Slot%2==0) In.Yaw=In.Right*60.*Dt;
            }
            return In;
        }
        if (PalmProof && Slot>=16)
        {
            if (AtTime(.4)) In.Attack=EMove::Burst;
            const int Next=FMath::CeilToInt(.68*Hz);
            In.Reset=Slot==20 && Tick==Next;
            In.Mode=Slot==21 && Tick==Next;
            In.Jump=Slot==22 && AtTime(.30);
            In.Dodge=Slot==23 && (AtTime(.73333) || AtTime(.90));
            if (In.Dodge) In.Right=1;
            return In;
        }
        if (Cover && Slot>=27)
        {
            const double T=Tick*Dt;
            if (Slot>=37)
            {
                In.Lock=Tick==0 || (Slot==39 && AtTime(.53));
                In.Dodge=AtTime(.4) || (Slot!=39 && AtTime(1.30));
                if (In.Dodge) In.Right=(Slot==38 ? 1 : -1)*(T<1. ? 1 : -1);
                if (Slot==39 && T>=.53)
                {
                    In.Forward=1;
                    if (T>=.9) In.Right=1;
                    if (T>=1.25) In.Yaw=75.*Dt;
                }
                return In;
            }
            const bool Exit=Slot==31 || Slot==32 || Slot>=35;
            const int Sign=Slot%2 ? -1 : 1;
            In.Lock=Tick==0 || (Exit && AtTime(.8));
            In.Dodge=Slot<35 && AtTime(.4);
            if (In.Dodge)
            {
                In.Forward=Slot<29 ? -1 : Slot>=33 ? 1 : 0;
                if (Slot>=29) In.Right=Sign;
            }
            if (Slot==28 && T>=1.1 && T<1.6) In.Forward=1;
            if (Exit && T>=.8 && T<1.8)
            {
                In.Forward=1;
                if (T>=1.10) In.Right=Sign;
                if (T>=1.40) In.Yaw=Sign*90.*Dt;
            }
            return In;
        }
        if (ContactShots && Slot>=27)
        {
            In.Lock=Tick==0;
            if (Slot==27 || Slot>=33)
            {
                const int Delay=Slot==27 ? 0 : 1;
                for (double Time : {.20,.70,1.23})
                    if (Tick==FMath::RoundToInt(Hz*Time)+Delay) In.Attack=EMove::Punch1;
            }
            else
            {
                if (AtTime(.4))
                    In.Attack=Slot==28 ? EMove::Punch1 : Slot==29 || Slot==32 ? EMove::Burst : EMove::Pull;
                In.Reset=(Slot==31 && AtTime(.65)) || (Slot==32 && AtTime(.77));
            }
            return In;
        }
        if (BodyReview)
        {
            const double T=Tick*Dt;
            In.Lock=Slot>=3 && Tick==0;
            if (Slot<4)
            {
                if (T>=.15 && T<.80) In.Forward=1;
                if (Slot==2 && T>=.73 && T<1.25) In.Right=1;
                if (Slot==3) In.Jump=AtTime(.33);
            }
            else if (Slot<13)
            {
                In.Dodge=AtTime(.40);
                if (In.Dodge && Slot!=12)
                {
                    static constexpr int Directions[][2]={{1,0},{1,1},{0,1},{-1,1},{-1,0},{-1,-1},{0,-1},{1,-1}};
                    In.Forward=Directions[Slot-4][0];
                    In.Right=Directions[Slot-4][1];
                }
            }
            else if (Slot==13)
            {
                if (AtTime(.10) || AtTime(.60) || AtTime(1.13)) In.Attack=EMove::Punch1;
            }
            else if (Slot==14)
            {
                if (AtTime(.10)) In.Attack=EMove::Pull;
                if (AtTime(.70)) In.Attack=EMove::Burst;
            }
            else { In.Jump=AtTime(.25); if (AtTime(.60)) In.Attack=EMove::Punch1; }
            return In;
        }
        if (StepReview)
        {
            const double T=Tick*Dt;
            In.Lock=Tick==0 || (Slot==2 && AtTime(1.4));
            if ((Slot<2 || Slot>=4) && T>=.2 && T<1.8) In.Right=Slot%2 ? -1 : 1;
            if (Slot==2 && T>=.1 && T<1.6)
            {
                In.Right=T<.95 ? 1 : -1;
                In.Forward=T<.55 ? 1 : T<.85 ? -1 : 0;
            }
            if (Slot==3 && T<1.7)
            {
                if (T<.6) In.Right=(Tick/FMath::Max(1,FMath::RoundToInt(Hz*.15)))%2 ? -1 : 1;
                else In.Forward=-1;
            }
            return In;
        }
        In.Lock = Slot<=2 ? AtTime(1.) : Slot!=6 && Slot!=14 && Tick==0;
        if (Slot>=15)
        {
            In.Lock=Slot!=19 && Slot!=22 && Tick==0;
            if (Slot==24 || Slot==25)
            {
                In.Right=Tick>=.5*Hz && Tick<1.5*Hz ? -1 : 0;
                In.Jump=Slot==25 && AtTime(.5);
                In.Lock=Tick==0 || AtTime(1.6);
            }
            else if (Slot==26)
            {
                if (Tick==FMath::RoundToInt(.2*Hz)+1 || Tick==FMath::RoundToInt(.70*Hz)+1 ||
                    Tick==FMath::RoundToInt(1.23*Hz)+1) In.Attack=EMove::Punch1;
            }
            else if (Slot==21 || Slot==22)
            {
                In.Jump=AtTime(.2);
                if (AtTime(.55)) In.Attack=EMove::Punch1;
            }
            else if (Slot==20)
            {
                if (AtTime(0.) || AtTime(.48) || AtTime(.95)) In.Attack=EMove::Punch1;
                In.Dodge=AtTime(1.7);
                if (In.Dodge) In.Forward=-1;
            }
            else
            {
                In.Dodge=AtTime(.4);
                if (In.Dodge) In.Forward=-1;
                if ((Slot==17 || Slot==23) && AtTime(.64)) In.Attack=EMove::Pull;
            }
            return In;
        }
        if (Slot==3 || Slot==4 || Slot==14)
        {
            if (AtTime(.20) || AtTime(.70) || AtTime(1.23)) In.Attack = EMove::Punch1;
        }
        if (Slot==5 || (Slot>=9 && Slot<=12))
        {
            In.Dodge = AtTime(.4);
            if (In.Dodge)
            {
                In.Forward = Slot==12 ? 1 : Slot==5 || Slot==9 ? -1 : 0;
                In.Right = Slot==10 ? -1 : Slot==11 ? 1 : 0;
            }
            if (Slot==9 && AtTime(.64)) In.Attack = EMove::Pull;
        }
        if (Slot==6)
        {
            In.Forward = Tick>=.1*Hz && Tick<.6*Hz;
            In.Jump = AtTime(.85);
        }
        if (Slot==7 || Slot==8)
        {
            In.Right = Tick>=.5*Hz && Tick<1.5*Hz;
            In.Jump = Slot==8 && AtTime(.5);
        }
        if (Slot==13) In.Forward = Tick>=.4*Hz && Tick<1.1*Hz;
        return In;
    }
    if (Slot>=UE_ARRAY_COUNT(Cases)) return In;
    MotionFrames = (FistProof ? 4 : UE_ARRAY_COUNT(Cases))*Span;
    auto At = [=](double Seconds) { return Tick==FMath::RoundToInt(Seconds*Hz); };
    if (Tick==0)
    {
        if (Frame)
        {
            Loop.Reset();
            Seeding = true;
            Present(Loop.Events[0]);
            Seeding = false;
        }
        constexpr int Range[] = {127,140,168,169,550,220,170};
        if (Slot>=16 && Slot<=19) Loop.P.Y = Loop.T.Y+Range[Slot-16];
        if (Slot==21 || Slot==22)
        {
            Loop.T.Y = 130;
            Loop.P.Y = Loop.T.Y+Range[Slot-16];
        }
        if (Slot==28) { Loop.P = {115,-380,0}; Loop.T = {115,-500,0}; }
        if (Slot==29) Loop.P.Y = 110;
        if (Slot==32 || Slot==34 || Slot==36 || Slot==38) Loop.T.Y = 130;
        if (Slot==34) { Loop.Camera.Yaw = 90; Loop.Facing = FVector(0,1,0); }
        if (Slot==37) Loop.P.Y = Loop.T.Y+Loop.StopDistance;
        if (Slot==24 || Slot==25)
        {
            Loop.T = {Slot==24 ? 115. : 75.,-530,0};
            Loop.P = {Loop.T.X,20,0};
        }
        if (Slot==26) Loop.T.Y = Loop.P.Y-170;
        if (Slot==3) Loop.T.Y = Loop.P.Y-220;
        if (Slot==4 || Slot==5 || (Slot>=6 && Slot<=9) || Slot==14) Loop.P.Y = Loop.T.Y+140;
        if (Slot==11 || Slot==13) Loop.P.Y = 540;
        Loop.Camera.Follow = Loop.P;
        Loop.Camera.Update(Loop.P,Loop.T,0,0,0,Loop.Shoulder);
        UE_LOG(LogTemp,Display,TEXT("M1Case case=%s round=%d first=%d last=%d placement=fixture side=%d"),
            Cases[Slot],Loop.Round,Frame,Frame+Span-1,Side);
    }
    In.Lock = ((Slot==1 || Slot==3 || Slot==7 || Slot==9 || Slot==11) && At(.1)) ||
        (Slot>=20 && Slot<=22 && At(1.));
    In.Jump = (Slot<=5 || (Slot>=12 && Slot<=15)) && At(.3);
    if (Slot==1 || Slot==14) In.Forward = Tick>=.2*Hz && Tick<.9*Hz ? 1 : 0;
    if (Slot==13) In.Forward = Tick>=.3*Hz && Tick<.8*Hz ? -1 : 0;
    if ((Slot==2 || (Slot>=24 && Slot<=27)) && At(.4)) In.Attack = EMove::Pull;
    if ((Slot==2 && At(.7)) || (Slot==3 && At(.4))) In.Attack = EMove::Burst;
    if ((Slot==4 && At(.355)) || (Slot==5 && At(.65)) || (Slot>=16 && Slot<=19 && At(.4))) In.Attack = EMove::Punch1;
    if ((Slot>=6 && Slot<=11) || Slot==23)
    {
        In.Dodge = At(.4);
        if ((Slot==6 || Slot==7 || Slot==11) && Tick>=.3*Hz && Tick<=.4*Hz) In.Forward = -1;
        if (In.Dodge && Slot==23) In.Forward = 1;
        if (In.Dodge && (Slot==8 || Slot==9)) In.Right = Slot==8 ? -1 : 1;
        if (Slot==7 && At(.95)) In.Attack = EMove::Pull;
    }
    if (Slot==28 || Slot==29)
    {
        In.Lock = Tick==0;
        In.Dodge = At(.03333) || At(.86667) || (Slot==29 && At(1.7));
        if (In.Dodge) In.Forward = -1;
        if (Slot==29 && Tick>=FMath::RoundToInt(1.2*Hz) && Tick<FMath::RoundToInt(1.6*Hz)) In.Forward = 1;
    }
    // Resume on the very next input edge after F5, without skipping a tick.
    if (Slot>=30 && Slot<=33)
    {
        constexpr double Cut[] = {.50,.70,.76667,.46667};
        if (At(.4))
        {
            In.Jump = Slot==33;
            In.Attack = Slot==32 ? EMove::Burst : Slot==33 ? EMove::Idle : EMove::Pull;
        }
        In.Reset = At(Cut[Slot-30]);
        if (Tick==FMath::RoundToInt(Cut[Slot-30]*Hz)+1) In.Attack = EMove::Pull;
    }
    if (Slot==34 && At(.4)) In.Attack = EMove::Burst;
    if (Slot==35)
    {
        if (At(.4)) In.Attack = EMove::Pull;
        In.Dodge = At(.5) || At(.60) || At(.92);
        if (In.Dodge) In.Forward = -1;
    }
    if (Slot==36)
    {
        const double U = double(Tick)/Hz;
        if (U<.60) In.Yaw = 180./(.60*Hz);
        In.Lock = At(.65) || At(1.65);
    }
    if (Slot==37)
    {
        In.Dodge = At(.2);
        if (In.Dodge) In.Forward = -1;
        if (At(.44)) In.Attack = EMove::Pull;
    }
    if (Slot==38)
    {
        // Burst connects at .68, then .12 active plus hit-stop. Reject an
        // early dodge and cancel at .90 while both wave and impact are live.
        if (At(.4)) In.Attack = EMove::Burst;
        In.Dodge = At(.73333) || At(.90);
        if (In.Dodge) In.Right = 1;
    }
    if (Slot==27 && At(.63333)) In.Reset = true;
    if (Slot==24 && At(.6)) In.Mode = true;
    if (Slot==12 && At(.5)) In.Reset = true;
    if (Slot==15 && At(.55)) In.Jump = In.Dodge = true;
    return In;
}

void ATrainingPawn::CheckMotion(double Dt)
{
    const int Span = 2*FMath::RoundToInt(1./Dt);
    const bool FistProof=!Study && FParse::Param(FCommandLine::Get(),TEXT("M1FistProof"));
    const int Slot = Frame/Span+(FistProof ? 16 : 0);
    const bool Valid = Loop.P.Size2D()<=560.001 && Loop.T.Size2D()<=574.001 &&
        Loop.Distance()>=65.999 && Loop.Height>=0 && Loop.Height<=90.001 &&
        FMath::IsNearlyEqual(GetActorLocation().Z,90.+Loop.Height,.001) &&
        !(Loop.Airborne && Loop.Invulnerable()) && !Loop.Camera.Eye.ContainsNaN();
    if (!Valid) ++AuditErrors;
    if (Shots && TrialBody && FParse::Param(FCommandLine::Get(),TEXT("M1Portrait"))) return;
    if (FistProof &&
        Loop.Events.ContainsByPredicate([](const FCue& C){ return C.Kind=="Hit" || C.Kind=="Miss"; }))
    {
        // Signed axial separation of the fixed end pose from the first
        // structural surface. Any digit counts for this measurement only.
        // A sweep from the same clear origin makes the predicate monotonic.
        if (!Loop.FistGeometry || Loop.Move!=EMove::Punch1 || Loop.Airborne) { ++AuditErrors; return; }
        const FVector Axis=Loop.Facing;
        const auto Touched=[&](double Offset)
        {
            const FTransform Feet(Axis.Rotation(),Loop.Feet()-Loop.T+Axis*Offset);
            const auto Query=Loop.FistGeometry->Strike(1,Loop.PunchFit.Distance,-1.,Feet,Axis*(Offset+30.));
            return (Query.AtEnd|Query.During)!=0;
        };
        double Lo=-30., Hi=55.;
        if (Touched(Lo) || !Touched(Hi)) { ++AuditErrors; return; }
        for (int Iteration=0; Iteration<18; ++Iteration)
        {
            const double Mid=(Lo+Hi)*.5;
            if (Touched(Mid)) Hi=Mid;
            else Lo=Mid;
        }
        if (Loop.Hits && Hi>.001) ++AuditErrors;
        UE_LOG(LogTemp,Display,TEXT("M1FistGap run=%s frame=%d slot=%d start=%.3f end=%.3f reach=%.2f signedCm=%.4f parts=%u sector=%d hits=%d damage=%d side=%d noFX=%d"),
            *RunIdentity,Frame,Slot,Loop.Distance()+Loop.FootTravel,Loop.Distance(),Loop.FistReach,
            (Lo+Hi)*.5,unsigned(Loop.EndParts),Loop.SectorPass,Loop.Hits,Loop.Damage,Side,NoFX);
    }
    if (Study && FParse::Param(FCommandLine::Get(),TEXT("M1ResetProof")))
    {
        const int Hz=Span/2;
        auto Sample=[&](int Case,int Offset,bool Pass)
        {
            int Posts=0;
            for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
                if (It->GetWorld()==GetWorld() && It->IsRegistered() && It->GetStaticMesh()==Dummy->GetStaticMesh()) ++Posts;
            if (!Pass || Posts!=1 || !Dummy->IsVisible() ||
                FVector::Dist2D(Dummy->GetComponentLocation(),Loop.T)>.01) ++AuditErrors;
            UE_LOG(LogTemp,Display,TEXT("M1ResetProof run=%s frame=%d case=%d offset=%d round=%d posts=%d p=(%.3f,%.3f) targetY=%.3f stage=%d z=%.3f stop=%.5f hits=%d id=%d errors=%d"),
                *RunIdentity,Frame,Case,Offset,Loop.Round,Posts,Loop.P.X,Loop.P.Y,Loop.T.Y,int(Loop.Stage),
                Loop.Height,Loop.Stop,Loop.Hits,Loop.Id,AuditErrors);
        };
        const auto AtY=[&](double Y){ return Loop.T.Equals(FVector(0,Y,0),.001); };
        if (Frame==Hz-1) Sample(-1,0,AtY(130) && Loop.Hits==1 && Loop.P.Y==350.);
        if (Frame==11*Hz/2) Sample(-1,1,AtY(130) && Loop.Hits==1 && Loop.Id==2 && Loop.Move==EMove::Pull);
        if (Frame==6*Hz) Sample(-1,2,AtY(340) && Loop.Hits==2 && Loop.Damage==60);
        for (int Case=0; Case<UE_ARRAY_COUNT(ResetProofCuts); ++Case)
        {
            const int Offset=Frame-FMath::RoundToInt(Hz*ResetProofCuts[Case]);
            if (Offset==-1)
            {
                const bool ValidBefore[]={
                    Loop.Stage==EStage::Dodge && Loop.Invulnerable(),
                    AtY(130) && Loop.P.Equals(FVector(0,-200,0),.001),
                    Loop.Airborne && Loop.Height>89.,
                    Loop.Stage==EStage::Travel && Loop.T.Y>-200. && Loop.T.Y<130.,
                    Loop.Stop>0. && Loop.Hits==1 && Loop.ChainUntil>Loop.Clock,
                    Loop.Stage==EStage::Windup && Loop.Move==EMove::Burst && Loop.Following
                };
                static_assert(UE_ARRAY_COUNT(ValidBefore)==UE_ARRAY_COUNT(ResetProofCuts));
                Sample(Case,Offset,ValidBefore[Case]);
            }
            if (!Offset) Sample(Case,Offset,Loop.P.Equals(FVector(0,350,0)) && AtY(-200) &&
                Loop.Events.Num()==1 && Loop.Events[0].Kind=="Reset" && !Loop.Camera.Locked &&
                Loop.Stage==EStage::Ready && Loop.Id==0 && !Loop.Airborne && Loop.Buffer==EMove::Idle &&
                !Loop.Hits && Loop.Stop==0 && Loop.ChainUntil<0 && Loop.Qi==Loop.Rules.QiInitial &&
                Loop.DodgeCD==0 && Loop.PullCD==0 && Loop.BurstCD==0 && Loop.Guide.Step==ELesson::Approach);
            if (Offset==1) Sample(Case,Offset,Loop.Id==1 && Loop.Move==EMove::Pull && Loop.Stage==EStage::Windup);
            if (Offset==Hz/2) Sample(Case,Offset,AtY(130) && Loop.Hits==1 && Loop.Damage==30 && Loop.Id==1);
        }
        return;
    }
    if (Study && FParse::Param(FCommandLine::Get(),TEXT("M1OmitProof")))
    {
        const bool Denied=Loop.Events.ContainsByPredicate([](const FCue& C){ return C.Kind=="DodgeDenied"; });
        const bool Started=Loop.Events.ContainsByPredicate([](const FCue& C){ return C.Kind=="Start" && C.Move==EMove::Dodge; });
        if ((Denied || Started) && (Loop.Hits!=5 || Loop.Damage!=185 || Loop.Guide.Step!=ELesson::Retreat ||
            (Denied && !Loop.CanDodge()) || (Started && Loop.Stage!=EStage::Dodge))) ++AuditErrors;
        if (Frame+1==MotionFrames && (Loop.Guide.Step!=ELesson::Complete || Loop.Chains!=2 ||
            Loop.Hits!=7 || Loop.Damage!=270)) ++AuditErrors;
        if (Denied || Started || Frame+1==MotionFrames)
            UE_LOG(LogTemp,Display,TEXT("M1OmitResult frame=%d denied=%d started=%d step=%d hits=%d damage=%d errors=%d"),
                Frame,Denied,Started,int(Loop.Guide.Step),Loop.Hits,Loop.Damage,AuditErrors);
        return;
    }
    if (Study && FParse::Param(FCommandLine::Get(),TEXT("M1ResourceProof")))
    {
        const int Hz=Span/2;
        if (Frame>=22*Hz)
        {
            const int R=(Frame-22*Hz)%(12*Hz)-1;
            const bool Free=Frame>=34*Hz;
            const bool Cd=R==7*Hz-1 || R==7*Hz+Hz/3;
            const bool Qi=R==10*Hz-1 || R==11*Hz;
            if (Cd || Qi || R==12*Hz-2)
            {
                if (Free!=(Loop.Guide.Step==ELesson::Free) || Loop.Id!=(Cd ? 1 : 2) || Loop.Hits ||
                    ((Cd || Qi) ? !Loop.Guide.Hint.Contains(TEXT("现已就绪")) : !Loop.Guide.Hint.IsEmpty())) ++AuditErrors;
                UE_LOG(LogTemp,Display,TEXT("M1Released frame=%d free=%d id=%d qi=%.4f cd=%.5f hint=%s errors=%d"),
                    Frame,Free,Loop.Id,Loop.Qi,Loop.BurstCD,*Loop.Guide.Hint,AuditErrors);
            }
            return;
        }
        if (Frame>=10*Hz)
        {
            const int R=Frame-10*Hz-1;
            const bool Cooling=R==Hz || R==7*Hz-1;
            const bool Empty=R==8*Hz || R==10*Hz-1;
            const bool Started=R==0 || R==7*Hz || R==10*Hz;
            if (Cooling || Empty || Started || R==1 || R<0 || Frame==22*Hz-1)
            {
                const int ExpectedId=R<0 ? 0 : R<7*Hz ? 1 : R<10*Hz ? 2 : 3;
                const double Paid=ExpectedId==0 ? 0. : ExpectedId==1 ? 30. : ExpectedId==2 ? 60. : 80.;
                const FName Expected=Cooling ? TEXT("Cooldown") : Empty ? TEXT("Exhausted") :
                    Started ? TEXT("Start") : R<0 ? TEXT("Reset") : R==1 ? TEXT("Repeat") : TEXT("Finish");
                if ((Cooling || Empty || Started || R<0) &&
                    !Loop.Events.ContainsByPredicate([&](const FCue& C){return C.Kind==Expected;})) ++AuditErrors;
                const double Remaining=R<0 ? 0. : (R<7*Hz ? 7. : 14.)-Loop.Clock;
                if (Loop.Id!=ExpectedId || Loop.Chains || FMath::Abs(Loop.Qi-Loop.Regen-(50.-Paid))>.001 ||
                    FMath::Abs(Loop.BurstCD-Remaining)>.001 || (ExpectedId<3 && Loop.PullCD>0.) ||
                    (R<=10*Hz && Loop.Hits) || (Frame==22*Hz-1 && Loop.Hits!=1)) ++AuditErrors;
                UE_LOG(LogTemp,Display,TEXT("M1Resource frame=%d round=%d id=%d expected=%s qi=%.5f regen=%.5f pull=%.5f burst=%.5f hits=%d t=%.6f real=%.6f errors=%d"),
                    Frame,Loop.Round,Loop.Id,*Expected.ToString(),Loop.Qi,Loop.Regen,Loop.PullCD,Loop.BurstCD,Loop.Hits,Loop.Clock,Loop.Real,AuditErrors);
            }
            return;
        }
        const FName Reject=Frame==FMath::RoundToInt(.95*Hz) ? FName(TEXT("Cooldown")) :
            Frame==FMath::RoundToInt(5.6*Hz) ? FName(TEXT("Exhausted")) : NAME_None;
        if (!Reject.IsNone())
        {
            const bool Found=Loop.Events.ContainsByPredicate([&](const FCue& C){return C.Kind==Reject;});
            const bool Late=Reject==TEXT("Exhausted");
            if (!Found || Loop.Id!=(Late ? 2 : 1) || FMath::Abs(Loop.Qi-Loop.Regen-(Late ? 0. : 30.))>.001 ||
                (Late ? Loop.PullCD>0. : FMath::Abs(Loop.PullCD+Loop.Clock-5.1)>.001)) ++AuditErrors;
        }
        if (Frame+1==10*Hz && (Loop.Id!=3 || Loop.Hits!=3 || Loop.Chains!=1 || Loop.PullCD<=0.)) ++AuditErrors;
        if (!Reject.IsNone() || Frame+1==10*Hz)
            UE_LOG(LogTemp,Display,TEXT("M1Resource frame=%d round=%d id=%d expected=%s qi=%.3f regen=%.3f cd=%.4f hits=%d chains=%d errors=%d"),
                Frame,Loop.Round,Loop.Id,*Reject.ToString(),Loop.Qi,Loop.Regen,Loop.PullCD,Loop.Hits,Loop.Chains,AuditErrors);
        return;
    }
    if (Veil && Study && FParse::Param(FCommandLine::Get(),TEXT("M1HoldProof")))
    {
        const int Case=Slot/3;
        const double Age=2.*(Frame%(3*Span))/Span;
        const bool Hit=Loop.Events.ContainsByPredicate([](const FCue& C){return C.Kind=="Hit";});
        if ((Case==7 || Case==8) && Age>=2.9 && Age<=4. && VeilAmount<.999) ++AuditErrors;
        if (Hit && (VeilAmount>0. || Dummy->GetMaterial(0)!=SolidPost)) ++AuditErrors;
        if (Hit || ((Case==7 || Case==8) && Age==4.))
            UE_LOG(LogTemp,Display,TEXT("M1VeilCheck frame=%d case=%d hit=%d lock=%d fade=%.3f errors=%d"),
                Frame,Case,Hit,Loop.Camera.Locked,VeilAmount,AuditErrors);
    }
    if (Frame%Span!=Span-1) return;
    if (Study)
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("M1RetryProof")))
        {
            if (Slot==4 && (Loop.Guide.Step!=ELesson::Pull || Loop.ChainUntil>=0 || Loop.PullCD>0 ||
                FMath::Abs(Loop.Distance()-Loop.Rules.PullStop)>.001)) ++AuditErrors;
            if (Slot==5 && (Loop.Guide.Step!=ELesson::Pull || Loop.Hits!=5 || Loop.ChainUntil>=0 ||
                Loop.PullCD<=0 || Loop.Distance()<=Loop.Rules.PullStop)) ++AuditErrors;
            if (Slot==8 && (Loop.Guide.Step!=ELesson::Complete || Loop.Chains!=1)) ++AuditErrors;
            if (Slot==9 && (Loop.Guide.Step!=ELesson::Free || Loop.Camera.Locked)) ++AuditErrors;
            if (Slot==10 && !Loop.Camera.Locked) ++AuditErrors;
            if (Slot>=11 && (Loop.Camera.Locked || Loop.Guide.Step!=(Slot==11 ? ELesson::Free : ELesson::Approach))) ++AuditErrors;
            UE_LOG(LogTemp,Display,TEXT("M1RetryEnd slot=%d step=%d hits=%d d=%.3f errors=%d"),
                Slot,int(Loop.Guide.Step),Loop.Hits,Loop.Distance(),AuditErrors);
            return;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("M1HoldProof")))
        {
            const int Case=Slot/3;
            const bool ExpectedLock=Case==3 || (Case==1 && Slot%3>0) || (Case==2 && Slot%3==2);
            if (Loop.Airborne || Loop.Camera.Locked!=(ExpectedLock || (Case==10 && Slot%3>0)) ||
                Loop.Round!=Case+1+int(Case>9 || (Case==9 && Slot%3>0))) ++AuditErrors;
            if ((Case==10 || Case==11) && Slot%3==2 && Loop.Hits!=1) ++AuditErrors;
            if ((Case==7 || Case==8) && Loop.Hits) ++AuditErrors;
            if (Veil && (Case==5 || Loop.Camera.Locked || (Case==9 && Slot%3>0)) && VeilAmount>0.) ++AuditErrors;
            if ((Case<2 || Case==4) && Span==120 &&
                FVector::Dist2D(Loop.P,FVector(68.166,-254.989,0))>.01) ++AuditErrors;
            if (Case==3 && Slot%3==2 && (FMath::Abs(Loop.Camera.Arm-485.)>.1 ||
                FMath::Abs(Loop.Camera.Angles.Pitch+14.)>.1)) ++AuditErrors;
            UE_LOG(LogTemp,Display,TEXT("M1HoldEnd case=%d frame=%d lock=%d errors=%d"),Case,Frame,Loop.Camera.Locked,AuditErrors);
            return;
        }
        if (Loop.Airborne || ((BodyReview ? Slot==3 || Slot==15 : Slot==6 || Slot==8) && Loop.LandedAt<0)) ++AuditErrors;
        if (FParse::Param(FCommandLine::Get(),TEXT("M1ControlProof")))
        {
            if ((Slot==37 || Slot==38) && (Loop.Id!=2 || !Loop.Camera.Locked)) ++AuditErrors;
            if ((Slot==31 || Slot==32 || Slot==35 || Slot==36 || Slot==39) && Loop.Camera.Locked) ++AuditErrors;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("M1JumpFollow")))
        {
            if (Slot>=4)
            {
                if (FMath::Abs(Loop.P.X-(Slot==4 ? 445. : -445.))>.01 || Loop.Camera.Locked) ++AuditErrors;
            }
            else if (Loop.LandedAt<.84 || Loop.LandedAt>.88 || Loop.Camera.Locked!=(Slot%2==1) ||
                FMath::Abs(Loop.P.X)<50. || Loop.P.Y>10.) ++AuditErrors;
            UE_LOG(LogTemp,Display,TEXT("M1JumpExit slot=%d landed=%.6f lock=%d p=%s"),Slot,Loop.LandedAt,Loop.Camera.Locked,*Loop.P.ToString());
        }
        if (BodyReview && FParse::Param(FCommandLine::Get(),TEXT("M1PalmProof")))
        {
            if (Slot==14 && (Loop.Hits!=2 || Loop.Chains!=1)) ++AuditErrors;
            if (Slot>=16 && Loop.Hits!=int(Slot!=18 && Slot!=19 && Slot!=20)) ++AuditErrors;
            if (StrokeBorn>=0 || (PalmStroke && PalmStroke->IsVisible())) ++AuditErrors;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("M1ContactShots")))
        {
            if ((Slot==27 || Slot>=33) && Loop.Hits!=3) ++AuditErrors;
            if (Slot>=28 && Slot<=32 && Loop.Hits!=0) ++AuditErrors;
        }
        UE_LOG(LogTemp,Display,TEXT("M1StudyEnd slot=%d hits=%d errors=%d"),Slot,Loop.Hits,AuditErrors);
        return;
    }
    // 127/140/168/169 cm. With real geometry, 168 passes the sector
    // gate but has no simultaneous palm or two-finger contact.
    const int SectorRange = Slot==16 ? 69 : Slot==17 ? 82 : Slot==18 ? 110 : 111;
    const bool Sector=FMath::Max(Loop.StopDistance-26.,double(SectorRange))<=Loop.FistReach;
    const bool Contact=Sector && (!Loop.FistGeometry || Slot<18);
    if (Slot>=16 && Slot<=19)
        UE_LOG(LogTemp,Display,TEXT("M1ContactCase slot=%d geometry=%d sector=%d end=%u expected=%d actual=%d"),
            Slot,Loop.FistGeometry.IsValid(),Loop.SectorPass,unsigned(Loop.EndParts),Contact,Loop.Hits);
    const int ExpectedHits = Slot==2 ? 2 :
        (Slot>=30 && Slot<=33) || Slot==35 || Slot==37 || Slot==38 ? 1 : Slot==3 || Slot==7 || Slot==24 || Slot==26 ? 1 : Slot==5 ? int(!Loop.FistGeometry && Loop.FistReach>=82) :
        Slot>=16 && Slot<=19 ? int(Contact) : 0;
    bool Pass = Loop.Hits==ExpectedHits && !Loop.Airborne && Loop.VerticalSpeed==0;
    if (Slot==2) Pass &= Loop.Chains==1 && Loop.Damage==85;
    if (Slot==6) Pass &= FMath::Abs(Loop.Distance()-650)<.01 && Loop.Facing.Y<-.999;
    if (Slot==8 || Slot==9) Pass &= FMath::Abs(FMath::Abs(Loop.P.X)-450)<.01;
    if (Slot==10 || Slot==23) Pass &= FMath::Abs(Loop.Distance()-FMath::Max(100.,Loop.StopDistance))<.01;
    if (Slot==11 || Slot==13) Pass &= FMath::Abs(Loop.P.Y-560)<.01;
    if (Slot==12) Pass &= Loop.LandedAt<0 && Loop.P.Y==350;
    if (Slot==14) Pass &= FMath::Abs(Loop.Distance()-Loop.StopDistance)<.01;
    if (Slot==15) Pass &= Loop.Id==0 && Loop.DodgeCD==0;
    if (Slot==24) Pass &= FMath::Abs(Loop.T.Y+200)<.001 && Loop.Guide.Step==ELesson::Free;
    if (Slot==25) Pass &= FMath::Abs(Loop.T.Y+382.00619+40.-RockShift())<.001 && Loop.Chains==0;
    if (Slot==27) Pass &= Loop.Id==0 && Loop.PullCD==0 && Loop.T.Y==-200;
    if (Slot==28 || Slot==29) Pass &= Loop.Id==(Slot==28 ? 2 : 3) && FMath::Abs(Loop.P.Y-(Slot==28 ? 520 : 560))<.01;
    if (Slot>=30 && Slot<=33) Pass &= Loop.Id==1 && Loop.T.Y==130 && Loop.DodgeCD==0;
    if (Slot==34) Pass &= Loop.BurstCD>0 && Loop.Chains==0;
    if (Slot==35) Pass &= Loop.Id==2 && Loop.Chains==0;
    if (Slot==36) Pass &= !Loop.Camera.Locked && FMath::Abs(Loop.Camera.Yaw+90)<1.;
    if (Slot==37) Pass &= Loop.Id==2 && FMath::Abs(Loop.Started-.48)<.001;
    if (Slot==38) Pass &= Loop.Id==2 && Loop.DodgeDir==EDodgeDir::Right && Loop.Damage==55 && Loop.BurstCD>0;
    if (!Pass) ++AuditErrors;
    UE_LOG(LogTemp,Display,TEXT("M1Motion slot=%d frame=%d round=%d expectedHits=%d hits=%d d=%.3f errors=%d"),
        Slot,Frame,Loop.Round,ExpectedHits,Loop.Hits,Loop.Distance(),AuditErrors);
}
