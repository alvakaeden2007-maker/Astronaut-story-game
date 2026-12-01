#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "StorySaveGame.generated.h"

UCLASS()
class STORYGAME_API UStorySaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<FName> Flags;

	UPROPERTY()
	FString LevelName;

	UPROPERTY()
	bool bHasPlayerTransform = false;

	UPROPERTY()
	FTransform PlayerTransform;

	UPROPERTY()
	FRotator ControlRotation = FRotator::ZeroRotator;

	UPROPERTY()
	FDateTime SavedAt;
};
