// Makes any actor talkable: add it to an NPC (e.g. your MetaHuman Blueprint), pick a dialogue
// Data Table and a start row. Optionally start somewhere else once a story flag is set
// ("we've met before").

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "StoryInteractable.h"
#include "TalkComponent.generated.h"

class UDataTable;

UCLASS(ClassGroup = (Story), meta = (BlueprintSpawnableComponent))
class STORYGAME_API UTalkComponent : public UActorComponent, public IStoryInteractable
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	TObjectPtr<UDataTable> Dialogue;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName StartRow = TEXT("Start");

	/** If this flag is set, start at AlternateStartRow instead. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName AlternateStartFlag;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName AlternateStartRow;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FText Prompt = NSLOCTEXT("Story", "Talk", "Talk");

	virtual void Interact_Implementation(AActor* InstigatorActor) override;
	virtual FText GetInteractPrompt_Implementation() const override { return Prompt; }
	virtual bool CanInteract_Implementation(AActor* InstigatorActor) const override { return Dialogue != nullptr; }
};
