// The story's memory: named flags ("MetNeighbour", "HasCellarKey", "Chapter2") that dialogue,
// doors and your Blueprints set and check, plus save / load of flags, level and player position.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "StoryStateSubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnStoryFlagChanged, FName, Flag, bool, bIsSet);

UCLASS()
class STORYGAME_API UStoryStateSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	UFUNCTION(BlueprintCallable, Category = "Story|State")
	void SetFlag(FName Flag);

	UFUNCTION(BlueprintCallable, Category = "Story|State")
	void ClearFlag(FName Flag);

	UFUNCTION(BlueprintPure, Category = "Story|State")
	bool HasFlag(FName Flag) const { return Flags.Contains(Flag); }

	UFUNCTION(BlueprintPure, Category = "Story|State")
	TArray<FName> GetFlags() const { return Flags.Array(); }

	/** Start a new game: clears every flag. */
	UFUNCTION(BlueprintCallable, Category = "Story|State")
	void ResetStory();

	/** Save flags, current level and player position. */
	UFUNCTION(BlueprintCallable, Category = "Story|Save")
	bool SaveStory(const FString& Slot = TEXT("Story"));

	/** Load a save: restores flags, opens the saved level if different, then puts the player back. */
	UFUNCTION(BlueprintCallable, Category = "Story|Save")
	bool LoadStory(const FString& Slot = TEXT("Story"));

	UFUNCTION(BlueprintPure, Category = "Story|Save")
	bool HasSave(const FString& Slot = TEXT("Story")) const;

	UPROPERTY(BlueprintAssignable, Category = "Story|State")
	FOnStoryFlagChanged OnFlagChanged;

private:
	void HandlePostLoadMap(UWorld* World);
	void ApplyPendingPlayerTransform();

	TSet<FName> Flags;

	bool bHasPending = false;
	FTransform PendingTransform;
	FRotator PendingControlRotation;
	FDelegateHandle PostLoadMapHandle;
};
