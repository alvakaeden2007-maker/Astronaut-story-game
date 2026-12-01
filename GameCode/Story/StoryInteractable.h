// Anything the player can press E on: doors, NPCs (via UTalkComponent), pickups, notes...
// Implement it on an actor or on one of its components, in C++ or in a Blueprint
// (Class Settings > Interfaces > Add > Story Interactable).

#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "StoryInteractable.generated.h"

UINTERFACE(MinimalAPI, Blueprintable)
class UStoryInteractable : public UInterface
{
	GENERATED_BODY()
};

class STORYGAME_API IStoryInteractable
{
	GENERATED_BODY()

public:
	/** Called when the player presses the interact key while looking at this. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Story|Interaction")
	void Interact(AActor* InstigatorActor);

	/** Short text for the on-screen prompt, e.g. "Open", "Talk", "Read". */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Story|Interaction")
	FText GetInteractPrompt() const;

	/** Return false to hide the prompt and ignore the key (e.g. during a cutscene). */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Story|Interaction")
	bool CanInteract(AActor* InstigatorActor) const;

	virtual void Interact_Implementation(AActor* InstigatorActor) {}
	virtual FText GetInteractPrompt_Implementation() const { return NSLOCTEXT("Story", "Interact", "Interact"); }
	virtual bool CanInteract_Implementation(AActor* InstigatorActor) const { return true; }
};
