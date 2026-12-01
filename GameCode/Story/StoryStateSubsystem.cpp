#include "StoryStateSubsystem.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "StorySaveGame.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"

void UStoryStateSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	PostLoadMapHandle = FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UStoryStateSubsystem::HandlePostLoadMap);
}

void UStoryStateSubsystem::Deinitialize()
{
	FCoreUObjectDelegates::PostLoadMapWithWorld.Remove(PostLoadMapHandle);
	Super::Deinitialize();
}

void UStoryStateSubsystem::SetFlag(FName Flag)
{
	if (!Flag.IsNone() && !Flags.Contains(Flag))
	{
		Flags.Add(Flag);
		OnFlagChanged.Broadcast(Flag, true);
	}
}

void UStoryStateSubsystem::ClearFlag(FName Flag)
{
	if (Flags.Remove(Flag) > 0)
	{
		OnFlagChanged.Broadcast(Flag, false);
	}
}

void UStoryStateSubsystem::ResetStory()
{
	Flags.Reset();
	bHasPending = false;
}

bool UStoryStateSubsystem::SaveStory(const FString& Slot)
{
	UWorld* World = GetGameInstance()->GetWorld();
	if (!World)
	{
		return false;
	}
	UStorySaveGame* Save = Cast<UStorySaveGame>(UGameplayStatics::CreateSaveGameObject(UStorySaveGame::StaticClass()));
	Save->Flags = Flags.Array();
	Save->LevelName = UGameplayStatics::GetCurrentLevelName(World, true);
	Save->SavedAt = FDateTime::Now();
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(World, 0))
	{
		if (APawn* Pawn = PC->GetPawn())
		{
			Save->bHasPlayerTransform = true;
			Save->PlayerTransform = Pawn->GetActorTransform();
			Save->ControlRotation = PC->GetControlRotation();
		}
	}
	return UGameplayStatics::SaveGameToSlot(Save, Slot, 0);
}

bool UStoryStateSubsystem::HasSave(const FString& Slot) const
{
	return UGameplayStatics::DoesSaveGameExist(Slot, 0);
}

bool UStoryStateSubsystem::LoadStory(const FString& Slot)
{
	UStorySaveGame* Save = Cast<UStorySaveGame>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
	UWorld* World = GetGameInstance()->GetWorld();
	if (!Save || !World)
	{
		return false;
	}
	Flags = TSet<FName>(Save->Flags);
	bHasPending = Save->bHasPlayerTransform;
	PendingTransform = Save->PlayerTransform;
	PendingControlRotation = Save->ControlRotation;

	if (!Save->LevelName.IsEmpty() && Save->LevelName != UGameplayStatics::GetCurrentLevelName(World, true))
	{
		UGameplayStatics::OpenLevel(World, FName(*Save->LevelName));  // HandlePostLoadMap finishes the job
	}
	else
	{
		ApplyPendingPlayerTransform();
	}
	return true;
}

void UStoryStateSubsystem::HandlePostLoadMap(UWorld* World)
{
	if (bHasPending && World)
	{
		// give the game mode a moment to spawn and possess the player
		FTimerHandle Handle;
		World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateUObject(this, &UStoryStateSubsystem::ApplyPendingPlayerTransform), 0.2f, false);
	}
}

void UStoryStateSubsystem::ApplyPendingPlayerTransform()
{
	UWorld* World = GetGameInstance()->GetWorld();
	APlayerController* PC = World ? UGameplayStatics::GetPlayerController(World, 0) : nullptr;
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!bHasPending || !Pawn)
	{
		return;
	}
	Pawn->SetActorTransform(PendingTransform, false, nullptr, ETeleportType::TeleportPhysics);
	PC->SetControlRotation(PendingControlRotation);
	bHasPending = false;
}
