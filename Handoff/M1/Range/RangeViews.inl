// This file is inserted only into the copy of AuditFrame under Saved.
// Leave the HUD, camera, battle and entry points of the game unchanged.
    if (FParse::Param(FCommandLine::Get(), TEXT("M1RangeViews")))
    {
        const int32 Tick = Frame%Frames;
        constexpr int32 Centers[] = {140, 220, 800};
        constexpr int32 Count = UE_ARRAY_COUNT(Centers)*13;
        if (Slot>=Count*2)
        {
            UE_LOG(LogTemp,Display,TEXT("M1RangeViews %s count=%d errors=%d"),
                AuditErrors ? TEXT("FAIL") : TEXT("PASS"), Slot, AuditErrors);
            FPlatformMisc::RequestExit(false);
            return;
        }
        const bool Locked = Slot>=Count;
        const int32 Band = (Slot%Count)/13;
        const int32 Distance = Centers[Band]+Slot%13-6;
        if (!Tick)
        {
            Loop.Reset();
            Present(Loop.Events[0]);
            if (Band==0) Loop.P.Y = Loop.T.Y+Distance;
            if (Band==1) Loop.T.Y = Loop.P.Y-Distance;
            if (Band==2)
            {
                Loop.P = FVector(400,0,0);
                Loop.T = FVector(400-Distance,0,0);
            }
            Loop.Facing = (Loop.T-Loop.P).GetSafeNormal2D();
            Loop.Camera.Yaw = Loop.Facing.Rotation().Yaw;
            Loop.Camera.Follow = Loop.P;
            Loop.Guide.Step = Band==0 ? ELesson::Punch : ELesson::Pull;
        }
        FInput In;
        In.Lock = !Tick && Locked;
        Loop.Advance(In,Dt);
        for (const auto& Cue : Loop.Events) Present(Cue);
        SyncPresentation(Dt);
        if (Tick==Frames-3)
        {
            const bool Valid = !HideOverlay && FMath::IsNearlyEqual(Loop.Distance(),double(Distance),.0001)
                && Loop.Camera.Locked==Locked && Loop.Hits==0 && Loop.P.Size2D()<=560
                && Loop.T.Size2D()<=574 && Loop.Guide.Step==(Band==0 ? ELesson::Punch : ELesson::Pull);
            if (!Valid) ++AuditErrors;
            const FString File = FString::Printf(TEXT("Range_%s_%03d.png"), Locked ? TEXT("Lock") : TEXT("Free"), Distance);
            FScreenshotRequest::RequestScreenshot(CaptureDir/File,false,false);
            UE_LOG(LogTemp,Display,TEXT("M1RangeView name=%s cm=%.2f locked=%d valid=%d"),
                *File,Loop.Distance(),Loop.Camera.Locked,Valid);
        }
        ++Frame;
        return;
    }
