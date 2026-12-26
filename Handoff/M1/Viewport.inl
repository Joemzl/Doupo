        TSharedPtr<SViewport> ViewportWidget = World->GetGameViewport()->GetGameViewportWidget();
        if (!ViewportWidget.IsValid()) return false;
        FSlateApplication& App = FSlateApplication::Get();
        if (Step==0 && S.Real >= .05 && Completed==0)
        {
            const bool Before = App.GetKeyboardFocusedWidget() == ViewportWidget;
            App.SetKeyboardFocus(ViewportWidget,EFocusCause::SetDirectly);
            Test.AddInfo(FString::Printf(TEXT("M1SlateInitial session=%d before=%d now=%d"),Session,Before,
                App.GetKeyboardFocusedWidget()==ViewportWidget));
        }
        auto Key = [this, &App, &ViewportWidget, World](FKey K, bool Down)
        {
            const bool FocusBefore = App.GetKeyboardFocusedWidget()==ViewportWidget;
            if (!FocusBefore)
            {
                Test.AddError(FString::Printf(TEXT("Keyboard focus left game session=%d step=%d key=%s pressed=%d"),Session,Step,*K.ToString(),Down));
                return;
            }
            bool Handled = false;
            if (K.IsMouseButton())
            {
                const FGeometry& G = ViewportWidget->GetCachedGeometry();
                const FVector2D Pos = G.LocalToAbsolute(G.GetLocalSize()*.5f);
                TSet<FKey> Buttons;
                if (Down) Buttons.Add(K);
                const FPointerEvent Mouse(0u,Pos,Pos,Buttons,K,0.f,FModifierKeysState());
                const FReply Reply = Down ? ViewportWidget->OnMouseButtonDown(G,Mouse) : ViewportWidget->OnMouseButtonUp(G,Mouse);
                Handled = Reply.IsEventHandled();
            }
            else
            {
                const FKeyEvent Event(K,FModifierKeysState(),0u,false,0u,0u);
                Handled = Down ? App.ProcessKeyDownEvent(Event) : App.ProcessKeyUpEvent(Event);
            }
            const bool FocusAfter = App.GetKeyboardFocusedWidget()==ViewportWidget;
            UE_LOG(LogTemp,Display,TEXT("M1Slate session=%d cycle=%d step=%d key=%s down=%d handled=%d focus=%d lit=%d"),
                Session,Completed+1,Step,*K.ToString(),Down,Handled,FocusAfter,!World->GetGameViewport()->EngineShowFlags.ShaderComplexity);
            Test.TestTrue(TEXT("Focus stays in the game viewport"),FocusAfter);
            Test.TestFalse(TEXT("Editor shortcuts did not enable shader complexity"),World->GetGameViewport()->EngineShowFlags.ShaderComplexity);
        };
